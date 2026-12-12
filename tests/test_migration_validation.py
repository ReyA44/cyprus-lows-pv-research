"""Comprehensive migration validation: refactored src/ and notebooks/ vs. legacy baselines.

All tests are marked ``local_data``:
- Excluded from lightweight CI via ``pytest -m "not local_data"`` (0 skips).
- Run locally via ``pytest -m local_data`` (explicit failures if required local files are missing; 0 skips).
- Every check runs in strict isolation (``tmp_path``) and verifies SHA-256 immutability of
  ``notebooks_legacy/`` and canonical datasets.

Set ``RUN_FULL_45Y_ERA5=1`` to optionally expand heavy NetCDF loops (NB02, NB04, NB07) from
the 4 representative edge-case seasons ``[1980, 1998, 2004, 2024]`` to all 45 seasons (1980–2024).
"""

from __future__ import annotations

import calendar
import hashlib
import json
import os
from pathlib import Path

import matplotlib
import metpy.calc as mpcalc
import numpy as np
import pandas as pd
import pytest
import xarray as xr
from scipy.ndimage import gaussian_filter, maximum_filter, uniform_filter
from scipy.stats import norm, spearmanr, theilslopes

matplotlib.use("Agg")

from src.atmospheric import (
    calculate_3d_vorticity_avg,
    choose_pv_stats,
    is_polar,
    linked_pv_max,
    smooth_pv,
)
from src.data_io import load_pv_path, load_rain, load_z_path, resolve_data_dir
from src.geo import assign_djf_season, djf_day, haversine_km, set_direction
from src.plotting import plot_corr_timeseries, plot_map
from src.pvi import (
    aggregate_pvi_to_seasonal,
    compute_normalized_components,
    compute_pvi_north,
    fit_normalization_constants,
    prepare_low_event_data,
    prepare_maxima_for_pvi,
)
from src.stats import mann_kendall_test, simple_sen_slope, trend_stats

REPO_ROOT = Path(__file__).resolve().parent.parent
LEGACY_DIR = REPO_ROOT / "notebooks_legacy"
ARCHIVE_DIR = REPO_ROOT / "archive"
WORKING_NB_DIR = REPO_ROOT / "notebooks"
DATA_DIR = resolve_data_dir()

# Representative seasons covering:
# - 1980: first season, leap year (4 Feb-29 linked lows), 11 missing PV links, 100 multi-candidate cases
# - 1998: peak hydrological rain-removal season (9.7% M / 10.3% C), 33 near-threshold vor3x3 cases
# - 2004: leap year, high missing-PV season (23 missing links)
# - 2024: final season, leap year, 92 multi-candidate cases, 12 missing PV links
REPRESENTATIVE_SEASONS = (
    list(range(1980, 2025))
    if os.environ.get("RUN_FULL_45Y_ERA5") == "1"
    else [1980, 1998, 2004, 2024]
)

# Documented numerical tolerances
FLOAT_ATOL_STRICT = 1e-12   # Exact algebraic / IEEE-754 identity (distance, direction, normalized arrays)
FLOAT_ATOL_METPY = 1e-6     # NetCDF / MetPy geospatial_laplacian / Gaussian filter floating-point parity
FLOAT_ATOL_STATS = 1e-9     # Mann-Kendall, Theil-Sen, Spearman rank statistics
FLOAT32_DIST_RTOL = 1e-6    # Legacy float32 ERA5 coords vs float64 haversine_km (~5e-7 rel, <1 m on 1000 km)
FLOAT32_DIST_ATOL = 1e-3    # km (1 meter) upper bound for float32 vs float64 Haversine distance


def _require_file(path: Path) -> Path:
    assert path.is_file(), f"Required local file missing (no silent skip allowed): {path}"
    return path


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_legacy_func(nb_path: Path, cell_idx: int, func_name: str, extra_globals: dict | None = None):
    """Extract and execute a single top-level function definition from a legacy notebook cell."""
    _require_file(nb_path)
    nb = json.load(open(nb_path, encoding="utf-8"))
    src = "".join(nb["cells"][cell_idx]["source"])
    marker = f"def {func_name}("
    assert marker in src, f"{marker} not found in {nb_path} cell {cell_idx}"
    start = src.index(marker)
    lines = src[start:].splitlines(keepends=True)
    end = 1
    while end < len(lines) and (lines[end].startswith(" ") or lines[end].strip() == ""):
        end += 1
    func_src = "".join(lines[:end])

    ns = {
        "np": np,
        "pd": pd,
        "xr": xr,
        "calendar": calendar,
        "Path": Path,
        "uniform_filter": uniform_filter,
        "gaussian_filter": gaussian_filter,
        "maximum_filter": maximum_filter,
        "norm": norm,
        "spearmanr": spearmanr,
        "theilslopes": theilslopes,
    }
    if extra_globals:
        ns.update(extra_globals)
    exec(func_src, ns)
    return ns[func_name]


def _critical_immutable_files() -> list[Path]:
    legacy_nbs = sorted(LEGACY_DIR.glob("*.ipynb"))
    data_files = [
        DATA_DIR / "Rain" / "rain.pkl",
        DATA_DIR / "processed" / "lows_pipeline" / "1" / "Centers_Cyprus_DJF_1980-2024_vor.pkl",
        DATA_DIR / "processed" / "lows_pipeline" / "1" / "Lows_Cyprus_DJF_1980-2024.pkl",
        DATA_DIR / "processed" / "lows_pipeline" / "2" / "sLows+PV>=0To2024.pkl",
        DATA_DIR / "processed" / "lows_pipeline" / "3" / "s0F1979-2024.pkl",
        DATA_DIR
        / "processed"
        / "unlinked_pv_maxpv_comparison"
        / "UnlinkedPV_maxpv_v4_regional_and_focused_percentile_boxes_DJF_1980-2024_regional_vs_characterized_maxima.pkl",
    ]
    return legacy_nbs + data_files


@pytest.fixture(scope="module", autouse=True)
def verify_legacy_and_data_immutability():
    """Record SHA-256 checksums before all migration tests and assert zero mutation afterward."""
    files = _critical_immutable_files()
    assert len(files) >= 14, "Expected 8 legacy notebooks + canonical data files."
    for f in files:
        _require_file(f)
    before = {str(f): _sha256(f) for f in files}
    yield
    after = {str(f): _sha256(f) for f in files}
    changed = [k for k in before if before[k] != after[k]]
    assert not changed, f"Immutability violation! Modified files: {changed}"


# =============================================================================
# PART A — Function-Level Equivalence (ALL migrated src/ functions vs legacy)
# =============================================================================


@pytest.mark.local_data
def test_func_geo_equivalence():
    linked_path = _require_file(DATA_DIR / "processed" / "lows_pipeline" / "2" / "sLows+PV>=0To2024.pkl")
    centers_path = _require_file(DATA_DIR / "processed" / "lows_pipeline" / "1" / "Centers_Cyprus_DJF_1980-2024_vor.pkl")
    rain_path = _require_file(DATA_DIR / "Rain" / "rain.pkl")

    linked = pd.read_pickle(linked_path)
    centers = pd.read_pickle(centers_path)
    rain = pd.read_pickle(rain_path)

    # 1. haversine_km vs notebooks_legacy/02 and 06 (coercing object-dtype Series from legacy pickle)
    leg_hav_02 = _load_legacy_func(LEGACY_DIR / "02_detect_cyprus_lows.ipynb", 4, "haversine")
    leg_hav_06 = _load_legacy_func(LEGACY_DIR / "06_pvi_formula_development.ipynb", 10, "haversine_km")
    lat1 = linked["lat"].astype(float)
    lon1 = linked["lon"].astype(float)
    lat2 = linked["latpv"].astype(float)
    lon2 = linked["lonpv"].astype(float)
    # Also verify haversine_km handles raw object-dtype Series directly without crashing
    new_d = haversine_km(linked["lat"], linked["lon"], linked["latpv"], linked["lonpv"])
    old_d02 = leg_hav_02(lat1, lon1, lat2, lon2)
    old_d06 = leg_hav_06(lat1, lon1, lat2, lon2)
    assert np.max(np.abs(new_d - old_d02)) <= FLOAT_ATOL_STRICT
    assert np.max(np.abs(new_d - old_d06)) <= FLOAT_ATOL_STRICT

    # 2. assign_djf_season vs notebooks_legacy/03 and 06
    leg_s03 = _load_legacy_func(LEGACY_DIR / "03_low_filtering_validation.ipynb", 4, "assign_djf_season")
    leg_s06 = _load_legacy_func(LEGACY_DIR / "06_pvi_formula_development.ipynb", 14, "season_from_dates")
    assert (assign_djf_season(centers["time"]).values == leg_s03(centers["time"]).values).all()
    assert (assign_djf_season(centers["time"]).values == leg_s06(centers["time"]).values).all()

    # 3. djf_day vs notebooks_legacy/08
    leg_djf = _load_legacy_func(LEGACY_DIR / "08_rain_trends_sen.ipynb", 4, "djf_day")
    dates = pd.to_datetime(rain["date"])
    assert [djf_day(d) for d in dates] == [leg_djf(d) for d in dates]

    # 4. set_direction vs archive/F_HelperFunctions.ipynb (including distance == 0 edge case)
    leg_dir = _load_legacy_func(ARCHIVE_DIR / "F_HelperFunctions.ipynb", 20, "set_direction")
    test_df = linked[["lon", "lat", "lonpv", "latpv", "distance"]].copy()
    zero_row = test_df.iloc[[0]].copy()
    zero_row["lonpv"] = zero_row["lon"]
    zero_row["latpv"] = zero_row["lat"]
    zero_row["distance"] = 0.0
    test_df = pd.concat([test_df, zero_row], ignore_index=True)
    test_df_f64 = test_df.astype(float)
    np.testing.assert_allclose(set_direction(test_df), leg_dir(test_df_f64), atol=FLOAT_ATOL_STRICT)


@pytest.mark.local_data
def test_func_data_io_equivalence():
    rain_path = _require_file(DATA_DIR / "Rain" / "rain.pkl")
    raw_dir = str(DATA_DIR / "raw") + "/"

    # 1. load_pv_path & load_z_path vs legacy NB04 / NB02 across all 180 monthly dates
    leg_pv = _load_legacy_func(LEGACY_DIR / "04_link_pv_maxima.ipynb", 4, "load_pv_data")
    leg_z = _load_legacy_func(LEGACY_DIR / "04_link_pv_maxima.ipynb", 4, "load_z_data")
    for season in range(1980, 2025):
        for month in (12, 1, 2, 3):
            year = season - 1 if month == 12 else season
            assert str(load_pv_path(month, year, DATA_DIR / "raw")) == leg_pv(month, year, raw_dir)
            assert str(load_z_path(month, year, DATA_DIR / "raw")) == leg_z(month, year, raw_dir)

    # 2. load_rain vs notebooks_legacy/08 and 07
    leg_rain_08 = _load_legacy_func(
        LEGACY_DIR / "08_rain_trends_sen.ipynb",
        4,
        "load_rain",
        extra_globals={"END_DATE": pd.Timestamp("2024-02-29")},
    )
    leg_rain_07 = _load_legacy_func(LEGACY_DIR / "07_unlinked_pv_comparison.ipynb", 24, "load_rain")
    pd.testing.assert_frame_equal(
        load_rain(rain_path, end_date="2024-02-29", require_djf=True),
        leg_rain_08(rain_path),
    )
    pd.testing.assert_frame_equal(
        load_rain(rain_path, end_date=None, require_djf=False).reset_index(drop=True),
        leg_rain_07(rain_path).sort_values("date").reset_index(drop=True),
    )


@pytest.mark.local_data
def test_func_atmospheric_equivalence():
    z_path = _require_file(load_z_path(2, 1980, DATA_DIR / "raw"))
    pv_path = _require_file(load_pv_path(1, 1980, DATA_DIR / "raw"))

    # 1. calculate_3d_vorticity_avg vs notebooks_legacy/02 & F_HelperFunctions
    leg_vor = _load_legacy_func(LEGACY_DIR / "02_detect_cyprus_lows.ipynb", 4, "calculate_3d_vorticity_avg")
    with xr.open_dataset(z_path) as ds_z:
        ds_z1 = ds_z.copy()
        ds_z1["laplacian"] = mpcalc.geospatial_laplacian(
            ds_z1["z"], latitude=ds_z1["latitude"], longitude=ds_z1["longitude"]
        )
        ds_z2 = ds_z1.copy(deep=True)
        out_new = calculate_3d_vorticity_avg(ds_z1, alpha=3)
        out_leg = leg_vor(ds_z2, alpha=3)
        np.testing.assert_allclose(out_new["vorticity"].values, out_leg["vorticity"].values, atol=FLOAT_ATOL_STRICT)
        np.testing.assert_allclose(out_new["vor3x3"].values, out_leg["vor3x3"].values, atol=FLOAT_ATOL_STRICT)

    # 2. smooth_pv & linked_pv_max vs notebooks_legacy/04
    leg_smooth = _load_legacy_func(LEGACY_DIR / "04_link_pv_maxima.ipynb", 4, "smooth_pv")
    leg_hav = _load_legacy_func(LEGACY_DIR / "04_link_pv_maxima.ipynb", 4, "haversine")
    leg_linked = _load_legacy_func(
        LEGACY_DIR / "04_link_pv_maxima.ipynb",
        4,
        "LinkedPVMax",
        extra_globals={"haversine": leg_hav, "MAX_PV_SEARCH_LON": 45.0},
    )
    leg_choose = _load_legacy_func(LEGACY_DIR / "04_link_pv_maxima.ipynb", 4, "choose_pv_stats")
    leg_polar = _load_legacy_func(ARCHIVE_DIR / "F_HelperFunctions.ipynb", 15, "IsPolar")

    with xr.open_dataset(pv_path) as ds_pv:
        ds_pv = ds_pv.copy()
        ds_pv["pv"] *= 1e6
        sl = ds_pv.isel(time=10).copy()
        sl["laplacian"] = mpcalc.geospatial_laplacian(
            sl["pv"], latitude=sl["latitude"], longitude=sl["longitude"]
        ) * 1e10
        sm_new = smooth_pv(sl, sigma=1)
        sm_leg = leg_smooth(sl, sigma=1)
        np.testing.assert_allclose(sm_new["pv"].values, sm_leg["pv"].values, atol=FLOAT_ATOL_STRICT)
        np.testing.assert_allclose(sm_new["laplacian"].values, sm_leg["laplacian"].values, atol=FLOAT_ATOL_STRICT)

        f_new, df_new = linked_pv_max(sm_new, 35.0, 35.0, 10.0, 0.0)
        f_leg, df_leg = leg_linked(sm_leg, 35.0, 35.0, 10.0, 0.0)
        assert f_new == f_leg
        for col in ("lons", "lats", "pv", "laplacian"):
            np.testing.assert_allclose(df_new[col].values, df_leg[col].values, atol=FLOAT_ATOL_STRICT)
        # Legacy haversine preserves float32 ERA5 coord dtype; src upcasts to float64 (~5e-7 relative diff)
        np.testing.assert_allclose(
            df_new["distance"].values,
            df_leg["distance"].astype(float).values,
            rtol=FLOAT32_DIST_RTOL,
            atol=FLOAT32_DIST_ATOL,
        )

        # 3. is_polar vs F_HelperFunctions
        p_new, m_new = is_polar(df_new, majority=True)
        p_leg, m_leg = leg_polar(df_leg, majority=True)
        assert p_new == p_leg
        for col in ("lons", "lats", "pv", "laplacian"):
            np.testing.assert_allclose(m_new[col].astype(float).values, m_leg[col].astype(float).values, atol=FLOAT_ATOL_STRICT)
        np.testing.assert_allclose(
            m_new["distance"].astype(float).values,
            m_leg["distance"].astype(float).values,
            rtol=FLOAT32_DIST_RTOL,
            atol=FLOAT32_DIST_ATOL,
        )

    # 4. choose_pv_stats across ALL 5 consensus branches
    cases = [
        # all_3_same
        [(30, 40, 8, -3, 100), (30, 40, 8, -3, 100), (30, 40, 8, -3, 100)],
        # 0_equals_1
        [(30, 40, 8, -3, 400), (30, 40, 8, -3, 400), (35, 36, 5, -1, 100)],
        # 0_equals_2
        [(30, 40, 8, -1, 100), (32, 42, 6, -3, 300), (30, 40, 8, -1, 100)],
        # 1_equals_2
        [(30, 40, 8, -1, 500), (32, 42, 6, -3, 200), (32, 42, 6, -3, 200)],
        # default_rank0
        [(30, 40, 8, -1, 500), (32, 42, 6, -3, 300), (35, 36, 4, -2, 100)],
    ]
    for rows in cases:
        df_c = pd.DataFrame(rows, columns=["lons", "lats", "pv", "laplacian", "distance"])
        assert choose_pv_stats(df_c, return_meta=True) == leg_choose(df_c, return_meta=True)


@pytest.mark.local_data
def test_func_stats_and_plotting_equivalence(tmp_path):
    rain_path = _require_file(DATA_DIR / "Rain" / "rain.pkl")
    rain = load_rain(rain_path, end_date="2024-02-29", require_djf=True)
    rain["season"] = assign_djf_season(rain["date"])
    seas = rain.groupby("season", as_index=False).agg(M=("M", "sum"), C=("C", "sum"))
    seas["R"] = seas["M"] / seas["C"]

    leg_mk_02 = _load_legacy_func(LEGACY_DIR / "02_detect_cyprus_lows.ipynb", 13, "mann_kendall_test")
    leg_mk_08 = _load_legacy_func(LEGACY_DIR / "08_rain_trends_sen.ipynb", 6, "mann_kendall_test")
    leg_sen_03 = _load_legacy_func(LEGACY_DIR / "03_low_filtering_validation.ipynb", 4, "simple_sen_slope")
    leg_ts_08 = _load_legacy_func(
        LEGACY_DIR / "08_rain_trends_sen.ipynb",
        6,
        "trend_stats",
        extra_globals={"mann_kendall_test": leg_mk_08},
    )

    for col in ("M", "C", "R"):
        vals = seas[col].to_numpy(dtype=float)
        x = seas["season"].to_numpy(dtype=float)

        mk_new = mann_kendall_test(vals)
        mk_02 = leg_mk_02(vals)
        mk_08 = leg_mk_08(vals)
        assert mk_new["trend"] == mk_02["trend"] == mk_08["trend"]
        assert abs(mk_new["p"] - mk_02["p"]) <= FLOAT_ATOL_STATS
        assert abs(mk_new["p"] - mk_08["p"]) <= FLOAT_ATOL_STATS

        s_new, _ = simple_sen_slope(vals, x)
        s_old = leg_sen_03(vals, x)
        assert abs(s_new - s_old) <= FLOAT_ATOL_STATS

        ts_new = trend_stats(vals, x)
        ts_old = leg_ts_08(vals, x)
        assert ts_new["n"] == ts_old["n"]
        assert ts_new["mk_trend"] == ts_old["mk_trend"]
        for key in ("sen_slope", "sen_intercept", "mk_p", "spearman_rho", "spearman_p"):
            assert abs(ts_new[key] - ts_old[key]) <= FLOAT_ATOL_STATS

    # Plotting smoke test (writes only to tmp_path; avoids Cartopy external shapefile access)
    fig, ax = plot_map(title="Migration validation smoke map", show=False)
    assert fig is not None and ax is not None
    fig2, _ = plot_corr_timeseries(seas.set_index("season"), "M", title="Smoke", show=False)
    fig2.savefig(tmp_path / "corr_smoke.png", dpi=72)
    assert (tmp_path / "corr_smoke.png").stat().st_size > 0


# =============================================================================
# PART B — Notebook / Pipeline Equivalence (NB02–NB08, isolated in tmp_path)
# =============================================================================


@pytest.mark.local_data
def test_nb02_detect_cyprus_lows_parity(tmp_path):
    """NB02: partial-period raw ERA5 Z vorticity parity + full 45-season filtering/grouping parity."""
    vor_cache_path = _require_file(DATA_DIR / "processed" / "lows_pipeline" / "1" / "Centers_Cyprus_DJF_1980-2024_vor.pkl")
    lows_path = _require_file(DATA_DIR / "processed" / "lows_pipeline" / "1" / "Lows_Cyprus_DJF_1980-2024.pkl")

    vor_ref = pd.read_pickle(vor_cache_path)
    lows_ref = pd.read_pickle(lows_path)

    # 1. Partial-period computational parity from raw CUTz_*.nc on representative seasons
    vor_sub = vor_ref[vor_ref["season"].isin(REPRESENTATIVE_SEASONS)].copy()
    vor_sub["vor3x3_new"] = np.nan
    vor_sub["vorticity_new"] = np.nan
    for season in REPRESENTATIVE_SEASONS:
        for month in (12, 1, 2):
            year = season - 1 if month == 12 else season
            mask = (vor_sub["season"] == season) & (vor_sub["month"] == month)
            ic = vor_sub[mask]
            if ic.empty:
                continue
            z_path = _require_file(load_z_path(month, year, DATA_DIR / "raw"))
            with xr.open_dataset(z_path) as igph:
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
    assert valid.sum() > 1000
    assert np.max(np.abs(vor_sub.loc[valid, "vor3x3"] - vor_sub.loc[valid, "vor3x3_new"])) <= FLOAT_ATOL_METPY
    assert np.max(np.abs(vor_sub.loc[valid, "vorticity"] - vor_sub.loc[valid, "vorticity_new"])) <= FLOAT_ATOL_METPY

    # 2. Full 45-season filtering, haversine distance, sorting & grouping parity
    c = vor_ref[vor_ref["vor3x3"] >= 1.75].copy()
    c["distance_from_ref"] = haversine_km(35.0, 36.0, c["lat"], c["lon"])
    c = c.sort_values(["time", "distance_from_ref"], ascending=[True, True])
    rebuilt = c.groupby("time", sort=True).agg(
        {"lat": list, "lon": list, "distance_from_ref": list, "vor3x3": list, "vorticity": list}
    )
    rebuilt.to_pickle(tmp_path / "Lows_rebuilt.pkl")
    assert len(rebuilt) == len(lows_ref) == 7320
    assert (rebuilt.index == lows_ref.index).all()
    assert list(rebuilt["lat"]) == list(lows_ref["lat"])
    assert list(rebuilt["lon"]) == list(lows_ref["lon"])
    assert list(rebuilt["vor3x3"]) == list(lows_ref["vor3x3"])


@pytest.mark.local_data
def test_nb03_low_filtering_validation_parity(tmp_path):
    """NB03: full 45-season execution parity of refactored working notebook into tmp_path."""
    nb_path = _require_file(WORKING_NB_DIR / "03_low_filtering_validation.ipynb")
    ref_rain_rep = _require_file(DATA_DIR / "processed" / "lows_pipeline" / "2" / "rain_validation_report.csv")
    ref_trend_rep = _require_file(DATA_DIR / "processed" / "lows_pipeline" / "2" / "low_day_trend_report.csv")

    nb = json.load(open(nb_path, encoding="utf-8"))
    ns = {"display": lambda *a, **k: None}
    orig_cwd = os.getcwd()
    try:
        os.chdir(WORKING_NB_DIR)
        for c in nb["cells"]:
            if c["cell_type"] == "code":
                code = "".join(c["source"])
                code = code.replace("SAVE_FIGS = True", "SAVE_FIGS = False")
                code = code.replace(
                    "OUT_DIR = DATA_DIR / 'processed' / 'lows_pipeline' / '2'",
                    f"OUT_DIR = Path({str(tmp_path)!r})",
                )
                exec(code, ns)
    finally:
        os.chdir(orig_cwd)

    new_rain_rep = pd.read_csv(tmp_path / "rain_validation_report.csv")
    old_rain_rep = pd.read_csv(ref_rain_rep)
    pd.testing.assert_frame_equal(new_rain_rep, old_rain_rep, atol=1e-6)

    new_trend_rep = pd.read_csv(tmp_path / "low_day_trend_report.csv")
    old_trend_rep = pd.read_csv(ref_trend_rep)
    pd.testing.assert_frame_equal(new_trend_rep, old_trend_rep, atol=1e-6)


@pytest.mark.local_data
def test_nb04_link_pv_maxima_parity():
    """NB04: partial-period ERA5 PV linking parity + full 45-season archived consistency."""
    lows_path = _require_file(DATA_DIR / "processed" / "lows_pipeline" / "1" / "Lows_Cyprus_DJF_1980-2024.pkl")
    linked_path = _require_file(DATA_DIR / "processed" / "lows_pipeline" / "2" / "sLows+PV>=0To2024.pkl")
    linked_csv_path = _require_file(DATA_DIR / "processed" / "lows_pipeline" / "2" / "sLows+PV>=0To2024.csv")
    miss_path = _require_file(DATA_DIR / "processed" / "lows_pipeline" / "2" / "s_missing_pv_links.csv")

    grouped = pd.read_pickle(lows_path)
    linked_ref = pd.read_pickle(linked_path)
    linked_csv = pd.read_csv(linked_csv_path)
    miss_ref = pd.read_csv(miss_path)

    # Full-period archived output consistency
    assert len(linked_ref) == len(linked_csv) == 6553
    assert len(miss_ref) == 767
    assert len(linked_ref) + len(miss_ref) == len(grouped) == 7320

    # Partial-period computational parity from raw CUTpv_*.nc over representative seasons
    selected = pd.DataFrame(
        {
            "lat": grouped["lat"].str[0],
            "lon": grouped["lon"].str[0],
        },
        index=pd.to_datetime(grouped.index),
    )
    seasons = assign_djf_season(selected.index)
    sel_sub = selected[seasons.isin(REPRESENTATIVE_SEASONS)]

    # Cache monthly datasets in memory for speed
    pv_cache: dict[tuple[int, int], xr.Dataset] = {}
    rebuilt_rows = {}
    missing_times = []
    for ts, row in sel_sub.iterrows():
        key = (int(ts.year), int(ts.month))
        if key not in pv_cache:
            p = _require_file(load_pv_path(key[1], key[0], DATA_DIR / "raw"))
            ds_m = xr.open_dataset(p).load()
            ds_m["pv"] = ds_m["pv"] * 1e6
            pv_cache[key] = ds_m
        ds = pv_cache[key].sel(time=ts).copy()
        ds["laplacian"] = mpcalc.geospatial_laplacian(
            ds["pv"], latitude=ds["latitude"], longitude=ds["longitude"]
        ) * 1e10
        ds = smooth_pv(ds, sigma=1)
        found, local_maxima = linked_pv_max(ds, float(row["lon"]), float(row["lat"]), 10.0, 0.0)
        if (not found) or local_maxima.empty:
            missing_times.append(ts)
            continue
        ranked = pd.DataFrame(
            [
                local_maxima.sort_values("pv", ascending=False).iloc[0],
                local_maxima.sort_values("laplacian", ascending=True).iloc[0],
                local_maxima.sort_values("distance", ascending=True).iloc[0],
            ]
        ).reset_index(drop=True)
        lonpv, latpv, pv, lap, dist, idx, reason = choose_pv_stats(ranked, return_meta=True)
        rebuilt_rows[ts] = {
            "lonpv": lonpv,
            "latpv": latpv,
            "pv": pv,
            "laplacian": lap,
            "distance": dist,
            "n_pv_candidates": len(local_maxima),
            "chosen_pv_idx": int(idx),
            "chosen_pv_reason": reason,
        }

    for ds_m in pv_cache.values():
        ds_m.close()

    ref_sub = linked_ref[assign_djf_season(pd.to_datetime(linked_ref.index)).isin(REPRESENTATIVE_SEASONS)]
    miss_dt = pd.to_datetime(miss_ref["time"])
    miss_sub = sorted(miss_dt[assign_djf_season(miss_dt).isin(REPRESENTATIVE_SEASONS)].tolist())

    assert sorted(missing_times) == miss_sub
    assert sorted(rebuilt_rows.keys()) == sorted(pd.to_datetime(ref_sub.index).tolist())

    rebuilt_df = pd.DataFrame.from_dict(rebuilt_rows, orient="index").sort_index()
    ref_sorted = ref_sub.sort_index()
    for col in ("lonpv", "latpv", "pv", "laplacian"):
        np.testing.assert_allclose(
            rebuilt_df[col].astype(float).values,
            ref_sorted[col].astype(float).values,
            atol=FLOAT_ATOL_METPY,
        )
    np.testing.assert_allclose(
        rebuilt_df["distance"].astype(float).values,
        ref_sorted["distance"].astype(float).values,
        rtol=FLOAT32_DIST_RTOL,
        atol=FLOAT32_DIST_ATOL,
    )
    assert (rebuilt_df["n_pv_candidates"].values == ref_sorted["n_pv_candidates"].astype(int).values).all()
    assert (rebuilt_df["chosen_pv_idx"].values == ref_sorted["chosen_pv_idx"].astype(int).values).all()
    reason_diff_mask = rebuilt_df["chosen_pv_reason"].values != ref_sorted["chosen_pv_reason"].values
    if reason_diff_mask.any():
        # Every diagnostic reason difference must be an exact-symmetry distance tie
        # (float32 vs float64 1-ULP tie-break between 0_equals_1 and all_3_same)
        # with zero effect on chosen_pv_idx or the selected PV maximum.
        for ts_diff in rebuilt_df.index[reason_diff_mask]:
            pair = {rebuilt_df.loc[ts_diff, "chosen_pv_reason"], ref_sorted.loc[ts_diff, "chosen_pv_reason"]}
            assert pair == {"0_equals_1", "all_3_same"}, f"Unexpected reason mismatch at {ts_diff}: {pair}"
            assert int(rebuilt_df.loc[ts_diff, "chosen_pv_idx"]) == 0


@pytest.mark.local_data
def test_nb05_build_low_event_series_full_parity(tmp_path):
    """NB05: full 45-season timeline rebuild from all 135 DJF ERA5 PV files into tmp_path."""
    linked_path = _require_file(DATA_DIR / "processed" / "lows_pipeline" / "2" / "sLows+PV>=0To2024.pkl")
    ref_series_path = _require_file(DATA_DIR / "processed" / "lows_pipeline" / "3" / "s0F1979-2024.pkl")

    centers = pd.read_pickle(linked_path).copy()
    centers.index = pd.to_datetime(centers.index)
    ref_full = pd.read_pickle(ref_series_path)

    chunks = []
    for season in range(1980, 2025):
        for month in (12, 1, 2):
            year = season if month in (1, 2) else season - 1
            pv_path = _require_file(load_pv_path(month, year, DATA_DIR / "raw"))
            with xr.open_dataset(pv_path) as ids:
                times = pd.to_datetime(ids["time"].values)
            tmp = pd.DataFrame(index=times).reindex(columns=centers.columns, fill_value=pd.NA)
            chunks.append(tmp)
        chunks.append(pd.DataFrame(index=[pd.Timestamp(season, 3, 1, 0)], data={c: pd.NA for c in centers.columns}))

    full = pd.concat(chunks, axis=0)
    full = full[~full.index.duplicated(keep="first")]
    full["linked_pv_exists"] = 0
    full.update(centers)
    full["linked_pv_exists"] = full["linked_pv_exists"].fillna(0).astype(int)
    full["date"] = full.index.normalize()
    full["06date"] = (full.index - pd.Timedelta(hours=6)).normalize()
    full.to_pickle(tmp_path / "s0F1979-2024_rebuilt.pkl")

    assert len(full) == len(ref_full)
    assert (full.index == pd.to_datetime(ref_full.index)).all()
    assert int(full["linked_pv_exists"].sum()) == int(ref_full["linked_pv_exists"].sum()) == 6553
    assert (full["date"].values == pd.to_datetime(ref_full["date"]).values).all()
    assert (full["06date"].values == pd.to_datetime(ref_full["06date"]).values).all()


@pytest.mark.local_data
def test_nb06_and_nb07_full_and_partial_parity(tmp_path):
    """NB06 (full 45y) + NB07 (full-month ERA5 detection across 4 rep Febs + full 45y Step 6 trends & Step 7 fixed PVI)."""
    low_events_path = _require_file(DATA_DIR / "processed" / "lows_pipeline" / "3" / "s0F1979-2024.pkl")
    rain_path = _require_file(DATA_DIR / "Rain" / "rain.pkl")
    upv_dir = DATA_DIR / "processed" / "unlinked_pv_maxpv_comparison"
    stem = "UnlinkedPV_maxpv_v4_regional_and_focused_percentile_boxes_DJF_1980-2024_regional_vs_characterized"
    maxima_path = _require_file(upv_dir / f"{stem}_maxima.pkl")
    trend_summary_csv = _require_file(upv_dir / f"{stem}_trend_summary.csv")
    fixed_pvi_csv = _require_file(upv_dir / f"{stem}_fixed_pvi_results.csv")
    fixed_pvi_pairwise_csv = _require_file(upv_dir / f"{stem}_fixed_pvi_pairwise.csv")

    # 1. NB06 full-period parity: refactored src.pvi vs legacy NB06 anchors
    raw = pd.read_pickle(low_events_path)
    rain = pd.read_pickle(rain_path)
    df_b, rain_b = prepare_low_event_data(raw, rain)
    consts = fit_normalization_constants(df_b)
    df_norm, _ = compute_normalized_components(
        df_b,
        pv_max=consts["pv_max"],
        lat_min=consts["lat_min"],
        lat_max=consts["lat_max"],
        sharpness_max=consts["sharpness_max"],
    )
    pvi1 = df_norm.copy()
    pvi1["pvi"] = pvi1["I"] ** 2.25
    s1 = aggregate_pvi_to_seasonal(pvi1, rain_b, time_label="T06")
    rho1, _ = spearmanr(s1["seasonal_pvi"], s1["R"])
    assert abs(rho1 - 0.10408) < 1e-4

    # 2. NB07 full-period Step 6 (seasonal PV trends) & Step 7 (fixed PVI-NORTH + pairwise)
    maxima_all = pd.read_pickle(maxima_path)
    rain_nb7 = load_rain(rain_path, end_date=None, require_djf=False)
    ref_trends = pd.read_csv(trend_summary_csv)
    ref_pvi = pd.read_csv(fixed_pvi_csv)
    ref_pairwise = pd.read_csv(fixed_pvi_pairwise_csv)

    # Execute refactored NB07 cells 2, 4, and 21 (Step 6 trends) strictly into tmp_path
    nb7_work = json.load(open(WORKING_NB_DIR / "07_unlinked_pv_comparison.ipynb", encoding="utf-8"))
    ns_work = {"display": lambda *a, **k: None, "maxima_all": maxima_all}
    orig_cwd = os.getcwd()
    try:
        os.chdir(WORKING_NB_DIR)
        for cell_i in (2, 4, 21):
            src = "".join(nb7_work["cells"][cell_i]["source"])
            if cell_i == 2:
                src = src.replace(
                    "OUT_DIR = BASE_PATH / 'processed' / 'unlinked_pv_maxpv_comparison'",
                    f"OUT_DIR = Path({str(tmp_path)!r})",
                )
            exec(src, ns_work)
    finally:
        os.chdir(orig_cwd)

    new_trends = pd.read_csv(tmp_path / f"{ns_work['OUT_STEM']}_trend_summary.csv")
    assert len(new_trends) == len(ref_trends) == 30
    merged_t = new_trends.merge(ref_trends, on=["dataset", "pv_threshold", "metric"], suffixes=("_new", "_ref"))
    assert len(merged_t) == 30
    assert (merged_t["n_new"] == merged_t["n_ref"]).all()
    assert (merged_t["mk_trend_new"] == merged_t["mk_trend_ref"]).all()
    for col in ("mean", "sen_slope", "mk_p", "pct_per_decade"):
        np.testing.assert_allclose(merged_t[f"{col}_new"], merged_t[f"{col}_ref"], atol=FLOAT_ATOL_STATS)

    # Step 7 fixed PVI-NORTH + pairwise parity
    base = prepare_maxima_for_pvi(maxima_all)
    pvi_lookup = {}
    for _, ref_row in ref_pvi.iterrows():
        sub = base[(base["dataset"] == ref_row["dataset"]) & (base["pv"] >= ref_row["pv_threshold"])]
        scored = compute_pvi_north(
            sub, x1=float(ref_row["x1_pv"]), x2=float(ref_row["x2_northness"]), use_existing_components=True
        )
        seas = aggregate_pvi_to_seasonal(scored, rain_nb7, time_label=ref_row["time"], group_cols=["dataset"])
        rho, p = spearmanr(seas["seasonal_pvi"], seas["R"])
        assert len(seas) == int(ref_row["n_seasons"])
        assert abs(rho - float(ref_row["spearman_rho"])) <= 1e-9
        assert abs(p - float(ref_row["spearman_p"])) <= 1e-9
        pvi_lookup[(ref_row["dataset"], int(ref_row["pv_threshold"]))] = (rho, p)

    for _, pw_row in ref_pairwise.iterrows():
        thr = int(pw_row["pv_threshold"])
        delta_rho = pvi_lookup[("focused_q15_q85", thr)][0] - pvi_lookup[("regional_PV", thr)][0]
        assert abs(delta_rho - float(pw_row["delta_rho_focused_minus_regional"])) <= 1e-9

    # 3. NB07 Step 3 partial-period raw ERA5 detection parity:
    # All timesteps of February across all 4 representative seasons (1980, 1998, 2004, 2024:
    # 3 leap years incl. Feb 29 + 1 non-leap year; 460 timesteps x 5 boxes = 2,300 box-timesteps).
    nb7_months = (
        [(season - 1 if m == 12 else season, m) for season in range(1980, 2025) for m in (12, 1, 2)]
        if os.environ.get("RUN_FULL_45Y_ERA5") == "1"
        else [(yr, 2) for yr in REPRESENTATIVE_SEASONS]
    )
    max_idx = pd.to_datetime(maxima_all.index)
    box_timesteps_checked = 0
    for cal_year, month in nb7_months:
        pv_file = _require_file(load_pv_path(month, cal_year, DATA_DIR / "raw"))
        ref_m = maxima_all[(max_idx.year == cal_year) & (max_idx.month == month)]
        with xr.open_dataset(pv_file) as ids:
            ids = ids.copy()
            ids["pv"] *= 1e6
            for t in pd.to_datetime(ids["time"].values):
                ds = ids.sel(time=t).copy()
                ds["laplacian"] = mpcalc.geospatial_laplacian(
                    ds["pv"], latitude=ds["latitude"], longitude=ds["longitude"]
                ) * 1e10
                ds_sm = smooth_pv(ds, sigma=1)
                for label, cfg in ns_work["SEARCH_CONFIGS"].items():
                    box_timesteps_checked += 1
                    cands = ns_work["detect_local_pv_candidates"](ds_sm, cfg, min_pv_value=0, max_laplacian=0)
                    chosen = None if cands.empty else ns_work["choose_strongest_pv"](cands)
                    ref_match = ref_m[(ref_m.index == t) & (ref_m["dataset"] == label)]
                    if chosen is None:
                        assert ref_match.empty
                    else:
                        assert len(ref_match) == 1
                        for cand_col, ref_col in (("lons", "lonpv"), ("lats", "latpv"), ("pv", "pv"), ("laplacian", "laplacian")):
                            assert abs(float(chosen[cand_col]) - float(ref_match[ref_col].iloc[0])) <= FLOAT_ATOL_METPY
    assert box_timesteps_checked >= 2300


@pytest.mark.local_data
def test_nb08_rain_trends_sen_full_parity(tmp_path):
    """NB08: full 45-season execution parity of refactored working notebook vs legacy outputs."""
    nb_path = _require_file(WORKING_NB_DIR / "08_rain_trends_sen.ipynb")
    nb = json.load(open(nb_path, encoding="utf-8"))
    ns = {"display": lambda *a, **k: None}
    orig_cwd = os.getcwd()
    try:
        os.chdir(WORKING_NB_DIR)
        for c in nb["cells"]:
            if c["cell_type"] == "code":
                code = "".join(c["source"])
                code = code.replace("SAVE_FIGURES = True", "SAVE_FIGURES = False")
                exec(code, ns)
    finally:
        os.chdir(orig_cwd)

    summary = ns["trend_report"]
    expected = {
        "M daily": (2724, 0.0, 0.3025, 0.0197),
        "C daily": (2724, 0.0, 0.1212, 0.0299),
        "M seasonal": (45, 1.026736, 0.5249, 0.0694),
        "C seasonal": (45, 1.147000, 0.2214, 0.1779),
        "R seasonal": (45, -0.001871, 0.1619, -0.2130),
    }
    for series_name, (exp_n, exp_sen, exp_mkp, exp_rho) in expected.items():
        row = summary[summary["series"] == series_name].iloc[0]
        assert int(row["n"]) == exp_n
        assert abs(float(row["sen_slope"]) - exp_sen) < 1e-5
        assert abs(float(row["mk_p"]) - exp_mkp) < 1e-4
        assert abs(float(row["spearman_rho"]) - exp_rho) < 1e-4
