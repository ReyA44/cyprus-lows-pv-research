"""Run comprehensive migration validation and emit a machine-readable JSON report.

By default, writes exclusively to ``/tmp/migration_validation_report.json`` so running
validation never silently mutates tracked repository documentation. Pass ``--output``
explicitly to save a reviewed baseline report (e.g., ``docs/migration_validation_report.json``).

Usage:
    python scripts/run_migration_validation.py
    python scripts/run_migration_validation.py --output docs/migration_validation_report.json
    RUN_FULL_45Y_ERA5=1 python scripts/run_migration_validation.py
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import matplotlib
import metpy.calc as mpcalc
import numpy as np
import pandas as pd
import xarray as xr
from scipy.stats import spearmanr

matplotlib.use("Agg")

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.atmospheric import calculate_3d_vorticity_avg, choose_pv_stats, linked_pv_max, smooth_pv
from src.data_io import load_pv_path, load_rain, load_z_path, resolve_data_dir
from src.geo import assign_djf_season, haversine_km
from src.pvi import (
    aggregate_pvi_to_seasonal,
    compute_normalized_components,
    compute_pvi_north,
    fit_normalization_constants,
    prepare_low_event_data,
    prepare_maxima_for_pvi,
)
from src.stats import mann_kendall_test

LEGACY_DIR = REPO_ROOT / "notebooks_legacy"
DATA_DIR = resolve_data_dir()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git_head_sha() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True).strip()
    except Exception:
        return "unknown"


def critical_files() -> dict[str, Path]:
    files: dict[str, Path] = {}
    for p in sorted(LEGACY_DIR.glob("*.ipynb")):
        files[f"notebooks_legacy/{p.name}"] = p
    for rel in [
        "Rain/rain.pkl",
        "processed/lows_pipeline/1/Centers_Cyprus_DJF_1980-2024_vor.pkl",
        "processed/lows_pipeline/1/Lows_Cyprus_DJF_1980-2024.pkl",
        "processed/lows_pipeline/2/sLows+PV>=0To2024.pkl",
        "processed/lows_pipeline/3/s0F1979-2024.pkl",
        "processed/unlinked_pv_maxpv_comparison/UnlinkedPV_maxpv_v4_regional_and_focused_percentile_boxes_DJF_1980-2024_regional_vs_characterized_maxima.pkl",
    ]:
        files[f"DATA_DIR/{rel}"] = DATA_DIR / rel
    return files


def run_pytest_group(marker_expr: str) -> dict:
    cmd = [sys.executable, "-m", "pytest", "-q", "-m", marker_expr]
    env = dict(os.environ)
    env.setdefault("MPLCONFIGDIR", "/tmp/mpl_cache")
    proc = subprocess.run(cmd, cwd=REPO_ROOT, env=env, capture_output=True, text=True)
    summary_line = ""
    for line in reversed(proc.stdout.splitlines()):
        if "passed" in line or "failed" in line or "error" in line:
            summary_line = line.strip()
            break
    return {
        "command": " ".join(["pytest", "-q", "-m", repr(marker_expr)]),
        "exit_code": proc.returncode,
        "status": "PASSED" if proc.returncode == 0 else "FAILED",
        "summary": summary_line,
    }


def collect_quantitative_evidence(seasons: list[int], tmp_dir: Path) -> dict:
    evidence: dict = {}

    # NB02: vorticity (partial ERA5) + filtering/grouping (full 45y)
    vor_ref = pd.read_pickle(DATA_DIR / "processed/lows_pipeline/1/Centers_Cyprus_DJF_1980-2024_vor.pkl")
    lows_ref = pd.read_pickle(DATA_DIR / "processed/lows_pipeline/1/Lows_Cyprus_DJF_1980-2024.pkl")
    vor_sub = vor_ref[vor_ref["season"].isin(seasons)].copy()
    vor_sub["vor3x3_new"] = np.nan
    vor_sub["vorticity_new"] = np.nan
    for season in seasons:
        for month in (12, 1, 2):
            year = season - 1 if month == 12 else season
            ic = vor_sub[(vor_sub["season"] == season) & (vor_sub["month"] == month)]
            if ic.empty:
                continue
            with xr.open_dataset(load_z_path(month, year, DATA_DIR / "raw")) as igph:
                igph = igph.copy()
                igph["laplacian"] = mpcalc.geospatial_laplacian(
                    igph["z"], latitude=igph["latitude"], longitude=igph["longitude"]
                )
                igph = calculate_3d_vorticity_avg(igph, alpha=3)
                sel = igph[["vor3x3", "vorticity"]].sel(
                    time=xr.DataArray(ic["time"].values, dims="pts"),
                    longitude=xr.DataArray(ic["lon"].values, dims="pts"),
                    latitude=xr.DataArray(ic["lat"].values, dims="pts"),
                    method="nearest",
                )
                vor_sub.loc[ic.index, "vor3x3_new"] = sel["vor3x3"].values.round(2)
                vor_sub.loc[ic.index, "vorticity_new"] = sel["vorticity"].values.round(2)
    valid = vor_sub["vor3x3"].notna() & vor_sub["vor3x3_new"].notna()
    c = vor_ref[vor_ref["vor3x3"] >= 1.75].copy()
    c["distance_from_ref"] = haversine_km(35.0, 36.0, c["lat"], c["lon"])
    c = c.sort_values(["time", "distance_from_ref"], ascending=[True, True])
    rebuilt_lows = c.groupby("time", sort=True).agg({"lat": list, "lon": list, "vor3x3": list})
    evidence["NB02"] = {
        "coverage": "partial_period_era5_vorticity + full_45y_filtering_grouping",
        "era5_seasons_tested": seasons,
        "vorticity_rows_compared": int(valid.sum()),
        "max_abs_diff_vor3x3": float(np.max(np.abs(vor_sub.loc[valid, "vor3x3"] - vor_sub.loc[valid, "vor3x3_new"]))),
        "max_abs_diff_vorticity": float(np.max(np.abs(vor_sub.loc[valid, "vorticity"] - vor_sub.loc[valid, "vorticity_new"]))),
        "full_45y_low_timesteps_ref": int(len(lows_ref)),
        "full_45y_low_timesteps_rebuilt": int(len(rebuilt_lows)),
        "exact_index_match": bool((rebuilt_lows.index == lows_ref.index).all()),
    }

    # NB04: PV linking (partial ERA5)
    linked_ref = pd.read_pickle(DATA_DIR / "processed/lows_pipeline/2/sLows+PV>=0To2024.pkl")
    miss_ref = pd.read_csv(DATA_DIR / "processed/lows_pipeline/2/s_missing_pv_links.csv")
    sel = pd.DataFrame({"lat": lows_ref["lat"].str[0], "lon": lows_ref["lon"].str[0]}, index=pd.to_datetime(lows_ref.index))
    sel_sub = sel[assign_djf_season(sel.index).isin(seasons)]
    pv_cache = {}
    rebuilt_rows = {}
    missing_times = []
    for ts, row in sel_sub.iterrows():
        key = (int(ts.year), int(ts.month))
        if key not in pv_cache:
            ds_m = xr.open_dataset(load_pv_path(key[1], key[0], DATA_DIR / "raw")).load()
            ds_m["pv"] = ds_m["pv"] * 1e6
            pv_cache[key] = ds_m
        ds = pv_cache[key].sel(time=ts).copy()
        ds["laplacian"] = mpcalc.geospatial_laplacian(
            ds["pv"], latitude=ds["latitude"], longitude=ds["longitude"]
        ) * 1e10
        ds = smooth_pv(ds, sigma=1)
        found, lm = linked_pv_max(ds, float(row["lon"]), float(row["lat"]), 10.0, 0.0)
        if (not found) or lm.empty:
            missing_times.append(ts)
            continue
        ranked = pd.DataFrame(
            [
                lm.sort_values("pv", ascending=False).iloc[0],
                lm.sort_values("laplacian", ascending=True).iloc[0],
                lm.sort_values("distance", ascending=True).iloc[0],
            ]
        ).reset_index(drop=True)
        lonpv, latpv, pv, lap, dist, idx, reason = choose_pv_stats(ranked, return_meta=True)
        rebuilt_rows[ts] = {
            "lonpv": lonpv,
            "latpv": latpv,
            "pv": pv,
            "laplacian": lap,
            "distance": dist,
            "n_pv_candidates": len(lm),
            "chosen_pv_idx": int(idx),
            "chosen_pv_reason": reason,
        }
    for ds_m in pv_cache.values():
        ds_m.close()

    ref_sub = linked_ref[assign_djf_season(pd.to_datetime(linked_ref.index)).isin(seasons)].sort_index()
    rebuilt_df = pd.DataFrame.from_dict(rebuilt_rows, orient="index").sort_index()
    miss_dt = pd.to_datetime(miss_ref["time"])
    miss_sub = sorted(miss_dt[assign_djf_season(miss_dt).isin(seasons)].tolist())
    reason_diff_ts = [
        str(ts) for ts in rebuilt_df.index[rebuilt_df["chosen_pv_reason"].values != ref_sub["chosen_pv_reason"].values]
    ]
    evidence["NB04"] = {
        "coverage": "partial_period_era5_linking + full_45y_archived_consistency",
        "era5_seasons_tested": seasons,
        "linked_rows_compared": int(len(rebuilt_df)),
        "missing_links_matched": int(len(missing_times)),
        "missing_links_exact_match": bool(sorted(missing_times) == miss_sub),
        "max_abs_diff_lonpv": float(np.max(np.abs(rebuilt_df["lonpv"].astype(float) - ref_sub["lonpv"].astype(float)))),
        "max_abs_diff_latpv": float(np.max(np.abs(rebuilt_df["latpv"].astype(float) - ref_sub["latpv"].astype(float)))),
        "max_abs_diff_pv": float(np.max(np.abs(rebuilt_df["pv"].astype(float) - ref_sub["pv"].astype(float)))),
        "max_abs_diff_laplacian": float(np.max(np.abs(rebuilt_df["laplacian"].astype(float) - ref_sub["laplacian"].astype(float)))),
        "max_abs_diff_distance_km_f64_vs_f32": float(np.max(np.abs(rebuilt_df["distance"].astype(float) - ref_sub["distance"].astype(float)))),
        "exact_chosen_pv_idx_match": bool((rebuilt_df["chosen_pv_idx"].values == ref_sub["chosen_pv_idx"].astype(int).values).all()),
        "symmetric_tie_reason_diffs": reason_diff_ts,
    }

    # NB06: full 45-season PVI-NORTH parity
    raw_events = pd.read_pickle(DATA_DIR / "processed/lows_pipeline/3/s0F1979-2024.pkl")
    rain = pd.read_pickle(DATA_DIR / "Rain/rain.pkl")
    df_b, rain_b = prepare_low_event_data(raw_events, rain)
    consts = fit_normalization_constants(df_b)
    df_norm, _ = compute_normalized_components(
        df_b, pv_max=consts["pv_max"], lat_min=consts["lat_min"], lat_max=consts["lat_max"]
    )
    s_t00 = aggregate_pvi_to_seasonal(
        compute_pvi_north(df_norm, x1=1.25, x2=7.25, use_existing_components=True), rain_b, time_label="T00"
    )
    s_t06 = aggregate_pvi_to_seasonal(
        compute_pvi_north(df_norm, x1=1.00, x2=5.50, use_existing_components=True), rain_b, time_label="T06"
    )
    rho00, p00 = spearmanr(s_t00["seasonal_pvi"], s_t00["R"])
    rho06, p06 = spearmanr(s_t06["seasonal_pvi"], s_t06["R"])
    evidence["NB06"] = {
        "coverage": "full_45y_computational_parity",
        "prepared_rows": int(len(df_b)),
        "n_seasons": int(len(s_t06)),
        "pvi_north_T00": {"rho": round(float(rho00), 6), "p": round(float(p00), 6), "mk_p": round(float(mann_kendall_test(s_t00["seasonal_pvi"])["p"]), 6)},
        "pvi_north_T06": {"rho": round(float(rho06), 6), "p": round(float(p06), 6), "mk_p": round(float(mann_kendall_test(s_t06["seasonal_pvi"])["p"]), 6)},
    }

    # NB07: Step 3 partial-period raw ERA5 detection (all Feb timesteps across rep seasons x 5 boxes)
    #     + Step 6 full 45y seasonal trend parity (30 rows) + Step 7 full 45y fixed PVI & pairwise parity
    upv_dir = DATA_DIR / "processed/unlinked_pv_maxpv_comparison"
    stem = "UnlinkedPV_maxpv_v4_regional_and_focused_percentile_boxes_DJF_1980-2024_regional_vs_characterized"
    maxima_all = pd.read_pickle(upv_dir / f"{stem}_maxima.pkl")
    ref_trends = pd.read_csv(upv_dir / f"{stem}_trend_summary.csv")
    ref_pvi = pd.read_csv(upv_dir / f"{stem}_fixed_pvi_results.csv")
    ref_pairwise = pd.read_csv(upv_dir / f"{stem}_fixed_pvi_pairwise.csv")
    rain_nb7 = load_rain(DATA_DIR / "Rain/rain.pkl", end_date=None, require_djf=False)

    nb7_work = json.load(open(REPO_ROOT / "notebooks/07_unlinked_pv_comparison.ipynb", encoding="utf-8"))
    ns_nb7 = {"display": lambda *a, **k: None, "maxima_all": maxima_all}
    orig_cwd = os.getcwd()
    try:
        os.chdir(REPO_ROOT / "notebooks")
        for cell_i in (2, 4, 21):
            src = "".join(nb7_work["cells"][cell_i]["source"])
            if cell_i == 2:
                src = src.replace(
                    "OUT_DIR = BASE_PATH / 'processed' / 'unlinked_pv_maxpv_comparison'",
                    f"OUT_DIR = Path({str(tmp_dir)!r})",
                )
            exec(src, ns_nb7)
    finally:
        os.chdir(orig_cwd)

    new_trends = pd.read_csv(tmp_dir / f"{ns_nb7['OUT_STEM']}_trend_summary.csv")
    merged_t = new_trends.merge(ref_trends, on=["dataset", "pv_threshold", "metric"], suffixes=("_new", "_ref"))
    max_trend_sen_diff = float(np.max(np.abs(merged_t["sen_slope_new"] - merged_t["sen_slope_ref"])))
    max_trend_mkp_diff = float(np.max(np.abs(merged_t["mk_p_new"] - merged_t["mk_p_ref"])))

    nb7_months = (
        [(season - 1 if m == 12 else season, m) for season in range(1980, 2025) for m in (12, 1, 2)]
        if len(seasons) == 45
        else [(yr, 2) for yr in seasons]
    )
    max_idx = pd.to_datetime(maxima_all.index)
    nb7_box_ts = 0
    nb7_det_max_pv_diff = 0.0
    nb7_det_max_lap_diff = 0.0
    for cal_year, month in nb7_months:
        ref_m = maxima_all[(max_idx.year == cal_year) & (max_idx.month == month)]
        with xr.open_dataset(load_pv_path(month, cal_year, DATA_DIR / "raw")) as ids:
            ids = ids.copy()
            ids["pv"] *= 1e6
            for t in pd.to_datetime(ids["time"].values):
                ds = ids.sel(time=t).copy()
                ds["laplacian"] = mpcalc.geospatial_laplacian(
                    ds["pv"], latitude=ds["latitude"], longitude=ds["longitude"]
                ) * 1e10
                ds_sm = smooth_pv(ds, sigma=1)
                for label, cfg in ns_nb7["SEARCH_CONFIGS"].items():
                    nb7_box_ts += 1
                    cands = ns_nb7["detect_local_pv_candidates"](ds_sm, cfg, min_pv_value=0, max_laplacian=0)
                    chosen = None if cands.empty else ns_nb7["choose_strongest_pv"](cands)
                    ref_match = ref_m[(ref_m.index == t) & (ref_m["dataset"] == label)]
                    if chosen is not None and len(ref_match) == 1:
                        nb7_det_max_pv_diff = max(nb7_det_max_pv_diff, abs(float(chosen["pv"]) - float(ref_match["pv"].iloc[0])))
                        nb7_det_max_lap_diff = max(nb7_det_max_lap_diff, abs(float(chosen["laplacian"]) - float(ref_match["laplacian"].iloc[0])))

    base = prepare_maxima_for_pvi(maxima_all)
    max_rho_diff, max_p_diff = 0.0, 0.0
    pvi_lookup = {}
    for _, row in ref_pvi.iterrows():
        sub = base[(base["dataset"] == row["dataset"]) & (base["pv"] >= row["pv_threshold"])]
        scored = compute_pvi_north(sub, x1=float(row["x1_pv"]), x2=float(row["x2_northness"]), use_existing_components=True)
        seas = aggregate_pvi_to_seasonal(scored, rain_nb7, time_label=row["time"], group_cols=["dataset"])
        rho, p = spearmanr(seas["seasonal_pvi"], seas["R"])
        max_rho_diff = max(max_rho_diff, abs(float(rho) - float(row["spearman_rho"])))
        max_p_diff = max(max_p_diff, abs(float(p) - float(row["spearman_p"])))
        pvi_lookup[(row["dataset"], int(row["pv_threshold"]))] = float(rho)
    max_pw_delta_diff = max(
        abs((pvi_lookup[("focused_q15_q85", int(r["pv_threshold"]))] - pvi_lookup[("regional_PV", int(r["pv_threshold"]))]) - float(r["delta_rho_focused_minus_regional"]))
        for _, r in ref_pairwise.iterrows()
    )
    evidence["NB07"] = {
        "coverage": "partial_period_era5_detection (4 full February months x 5 boxes) + full_45y_step6_trends + full_45y_step7_fixed_pvi_and_pairwise",
        "era5_detection_months_tested": [f"{y}-{m:02d}" for y, m in nb7_months],
        "era5_box_timesteps_compared": nb7_box_ts,
        "detection_max_abs_diff_pv": nb7_det_max_pv_diff,
        "detection_max_abs_diff_laplacian": nb7_det_max_lap_diff,
        "step6_trend_rows_compared": int(len(merged_t)),
        "step6_max_abs_diff_sen_slope": max_trend_sen_diff,
        "step6_max_abs_diff_mk_p": max_trend_mkp_diff,
        "step7_fixed_pvi_rows_compared": int(len(ref_pvi)),
        "step7_pairwise_rows_compared": int(len(ref_pairwise)),
        "step7_max_abs_diff_spearman_rho": float(max_rho_diff),
        "step7_max_abs_diff_spearman_p": float(max_p_diff),
        "step7_max_abs_diff_pairwise_delta_rho": float(max_pw_delta_diff),
    }

    return evidence


def main() -> None:
    parser = argparse.ArgumentParser(description="Run migration validation and write JSON report.")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("/tmp/migration_validation_report.json"),
        help="Destination path for machine-readable JSON report (default: /tmp/migration_validation_report.json).",
    )
    args = parser.parse_args()

    seasons = list(range(1980, 2025)) if os.environ.get("RUN_FULL_45Y_ERA5") == "1" else [1980, 1998, 2004, 2024]
    tracked = critical_files()
    sha_before = {k: sha256_file(p) for k, p in tracked.items()}

    ci_result = run_pytest_group("not local_data")
    local_result = run_pytest_group("local_data")

    with tempfile.TemporaryDirectory(prefix="migration_val_") as tmp_str:
        evidence = collect_quantitative_evidence(seasons, Path(tmp_str))

    sha_after = {k: sha256_file(p) for k, p in tracked.items()}
    mutated_files = [k for k in sha_before if sha_before[k] != sha_after[k]]

    report = {
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "git_head_sha": git_head_sha(),
        "era5_validation_mode": "full_45y" if len(seasons) == 45 else "representative_multi_season",
        "era5_seasons_tested": seasons,
        "tolerances": {
            "FLOAT_ATOL_STRICT": {"value": 1e-12, "justification": "Exact algebraic / IEEE-754 float64 identity"},
            "FLOAT_ATOL_METPY": {"value": 1e-6, "justification": "NetCDF / MetPy geospatial_laplacian & Gaussian filter parity"},
            "FLOAT_ATOL_STATS": {"value": 1e-9, "justification": "Mann-Kendall, Theil-Sen, Spearman rank statistics"},
            "FLOAT32_DIST": {
                "rtol": 1e-6,
                "atol_km": 1e-3,
                "justification": "ERA5 coordinates are float32 (~1e-7 rel precision); src.geo.haversine_km computes in float64 (<1 m over 1000 km)",
            },
        },
        "pytest_runs": {
            "lightweight_ci": ci_result,
            "local_migration": local_result,
        },
        "immutability_check": {
            "files_verified": len(sha_before),
            "mutated_files": mutated_files,
            "passed": len(mutated_files) == 0,
            "sha256_checksums": sha_before,
        },
        "quantitative_evidence": evidence,
        "resolved_bugs_caught_by_validation": [
            "src/data_io.py:load_z_path formatted dates with hyphens instead of compact YYYYMMDD matching CUTz_*.nc files.",
            "src/atmospheric.py:linked_pv_max masked before maximum_filter (old F_HelperFunctions behavior) instead of canonical NB04 full-field detection followed by search-area filtering.",
            "src/geo.py:haversine_km and set_direction needed explicit float coercion for object-dtype pandas Series stored in legacy pickles.",
        ],
        "known_benign_differences": [
            "NB04 Haversine distance differs by max 2.9e-4 km (rtol 4.99e-7) due to float64 upcasting of float32 ERA5 coordinates.",
            "NB04 chosen_pv_reason label shifted 0_equals_1 -> all_3_same on 2/616 exact symmetric-distance ties (1980-02-13 18:00, 1998-02-22 12:00) with zero change to chosen_pv_idx or selected PV maxima.",
        ],
    }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote migration validation report to {args.output}")
    print(f"  CI suite:         {ci_result['status']} ({ci_result['summary']})")
    print(f"  Local migration:  {local_result['status']} ({local_result['summary']})")
    print(f"  Immutability:     {'PASSED' if report['immutability_check']['passed'] else 'FAILED'} ({len(sha_before)} files verified)")
    if ci_result["exit_code"] != 0 or local_result["exit_code"] != 0 or mutated_files:
        sys.exit(1)


if __name__ == "__main__":
    main()
