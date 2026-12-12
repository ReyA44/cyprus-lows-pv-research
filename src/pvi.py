"""Potential Vorticity Index (PVI) preparation, normalization, scoring, and seasonal aggregation.

Exact behavioral parity with:
- ``notebooks_legacy/06_pvi_formula_development.ipynb`` (linked-PV development workflow)
- ``notebooks_legacy/07_unlinked_pv_comparison.ipynb`` (unlinked PV regional vs. focused comparison)
"""

from __future__ import annotations

from typing import Iterable

import numpy as np
import pandas as pd

from .geo import assign_djf_season

TIME_DEFINITIONS: dict[str, str] = {
    "T00": "date",
    "T06": "06date",
}

AGGREGATION_SPECS: dict[str, dict[str, str]] = {
    "daily_max__seasonal_mean": {"daily_agg": "max", "seasonal_agg": "mean"},
    "daily_mean__seasonal_mean": {"daily_agg": "mean", "seasonal_agg": "mean"},
    "daily_sum__seasonal_sum": {"daily_agg": "sum", "seasonal_agg": "sum"},
    "daily_max__seasonal_sum": {"daily_agg": "max", "seasonal_agg": "sum"},
    "daily_mean__seasonal_sum": {"daily_agg": "mean", "seasonal_agg": "sum"},
}


def ensure_time_alignment_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Ensure ``DatetimeIndex`` plus ``date`` (00 UTC) and ``06date`` (06 UTC rain-day) columns."""
    out = df.copy()
    if not isinstance(out.index, pd.DatetimeIndex):
        out.index = pd.to_datetime(out.index)
    out.index.name = "time"

    if "date" not in out.columns:
        out["date"] = out.index.normalize()
    else:
        out["date"] = pd.to_datetime(out["date"])

    if "06date" not in out.columns:
        out["06date"] = (out.index - pd.Timedelta(hours=6)).normalize()
    else:
        out["06date"] = pd.to_datetime(out["06date"])

    return out


def prepare_low_event_data(
    low_df: pd.DataFrame,
    rain_df: pd.DataFrame | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame | None]:
    """Reproduce Notebook 06 input filtering on the 6-hourly low-event timeline.

    - Coerces numeric low/PV columns
    - Retains only linked timesteps (``linked_pv_exists == 1``)
    - Drops rows with NaN in ``['pv', 'latpv', 'lonpv', 'laplacian']``
    - Computes ``pv_positive = pv.clip(lower=0)`` and ``sharpness = (-laplacian).clip(lower=0)``
    - Ensures ``date`` and ``06date`` columns exist
    """
    df = ensure_time_alignment_columns(low_df)

    numeric_cols = [
        "lat",
        "lon",
        "distance_from_35N_36E",
        "vor3x3",
        "vorticity",
        "lonpv",
        "latpv",
        "pv",
        "laplacian",
        "distance",
        "n_pv_candidates",
        "linked_pv_exists",
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    if "linked_pv_exists" in df.columns:
        df = df[df["linked_pv_exists"].eq(1)].copy()

    required_pv = ["pv", "latpv", "lonpv", "laplacian"]
    missing = [c for c in required_pv if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required low-event PV columns: {missing}")

    df = df.dropna(subset=required_pv).copy()
    df["pv_positive"] = df["pv"].clip(lower=0.0)
    df["sharpness"] = (-df["laplacian"]).clip(lower=0.0)

    if rain_df is None:
        return df, None

    rain_use = rain_df.copy()
    rain_use["date"] = pd.to_datetime(rain_use["date"])
    rain_use = rain_use[["date", "M", "C"]].copy()
    rain_use["M"] = pd.to_numeric(rain_use["M"], errors="coerce")
    rain_use["C"] = pd.to_numeric(rain_use["C"], errors="coerce")
    return df, rain_use


def fit_normalization_constants(df: pd.DataFrame) -> dict[str, float]:
    """Compute fixed normalization constants from a development sample (Notebook 06)."""
    pv_pos = df["pv_positive"] if "pv_positive" in df.columns else df["pv"].clip(lower=0.0)
    pv_max = float(pv_pos.max())
    lat_min = float(df["latpv"].min())
    lat_max = float(df["latpv"].max())
    lat_range = lat_max - lat_min

    if not np.isfinite(pv_max) or pv_max <= 0:
        raise ValueError("pv_max must be finite and strictly positive.")
    if not np.isfinite(lat_range) or lat_range <= 0:
        raise ValueError("lat_max must be strictly greater than lat_min.")

    constants: dict[str, float] = {
        "pv_max": pv_max,
        "lat_min": lat_min,
        "lat_max": lat_max,
        "lat_range": lat_range,
    }
    if "sharpness" in df.columns or "laplacian" in df.columns:
        sharp = df["sharpness"] if "sharpness" in df.columns else (-df["laplacian"]).clip(lower=0.0)
        sharp_max = float(sharp.max())
        if np.isfinite(sharp_max) and sharp_max > 0:
            constants["sharpness_max"] = sharp_max
    return constants


def compute_normalized_components(
    df: pd.DataFrame,
    pv_max: float | None = None,
    lat_min: float | None = None,
    lat_max: float | None = None,
    sharpness_max: float | None = None,
    groupby_col: str | None = None,
) -> tuple[pd.DataFrame, dict[str, float]]:
    """Compute normalized intensity ``I`` and direct northness ``N`` (and ``S`` if present), all capped in ``[0, 1]``.

    Supports two explicit normalization modes:
    1. **Fixed constants** (Notebook 06): pass ``pv_max``, ``lat_min``, ``lat_max`` from
       :func:`fit_normalization_constants` (or omit to fit on ``df`` once).
    2. **Dataset-specific constants** (Notebook 07): pass ``groupby_col='dataset'`` to normalize
       each search-region dataset independently before PV thresholding.
    """
    out = df.copy()
    pv_pos = out["pv_positive"] if "pv_positive" in out.columns else out["pv"].clip(lower=0.0)

    if groupby_col is not None:
        if groupby_col not in out.columns:
            raise ValueError(f"groupby_col '{groupby_col}' not found in DataFrame.")
        pv_max_s = out.groupby(groupby_col)["pv"].transform("max")
        lat_min_s = out.groupby(groupby_col)["latpv"].transform("min")
        lat_max_s = out.groupby(groupby_col)["latpv"].transform("max")
        lat_range_s = lat_max_s - lat_min_s
        if (pv_max_s <= 0).any() or (~np.isfinite(pv_max_s)).any():
            raise ValueError("Non-positive or non-finite group pv_max encountered.")
        if (lat_range_s <= 0).any() or (~np.isfinite(lat_range_s)).any():
            raise ValueError("Non-positive or non-finite group latitude range encountered.")

        out["pv_max_dataset"] = pv_max_s
        out["lat_min_dataset"] = lat_min_s
        out["lat_max_dataset"] = lat_max_s
        out["lat_range_dataset"] = lat_range_s
        out["I"] = (pv_pos / pv_max_s).clip(lower=0.0, upper=1.0)
        out["N"] = ((out["latpv"] - lat_min_s) / lat_range_s).clip(lower=0.0, upper=1.0)
        return out, {}

    fitted = fit_normalization_constants(out)
    pv_norm_max = fitted["pv_max"] if pv_max is None else float(pv_max)
    lat_lo = fitted["lat_min"] if lat_min is None else float(lat_min)
    lat_hi = fitted["lat_max"] if lat_max is None else float(lat_max)
    lat_range = lat_hi - lat_lo

    if not np.isfinite(pv_norm_max) or pv_norm_max <= 0:
        raise ValueError("pv_max must be finite and strictly positive.")
    if not np.isfinite(lat_range) or lat_range <= 0:
        raise ValueError("lat_max must be strictly greater than lat_min.")

    out["I"] = (pv_pos / pv_norm_max).clip(lower=0.0, upper=1.0)
    out["N"] = ((out["latpv"] - lat_lo) / lat_range).clip(lower=0.0, upper=1.0)

    constants = {
        "pv_max": pv_norm_max,
        "lat_min": lat_lo,
        "lat_max": lat_hi,
        "lat_range": lat_range,
    }
    if "sharpness" in out.columns or "laplacian" in out.columns:
        sharp = out["sharpness"] if "sharpness" in out.columns else (-out["laplacian"]).clip(lower=0.0)
        s_max = fitted.get("sharpness_max") if sharpness_max is None else float(sharpness_max)
        if s_max is not None and np.isfinite(s_max) and s_max > 0:
            out["S"] = (sharp / s_max).clip(lower=0.0, upper=1.0)
            constants["sharpness_max"] = s_max

    return out, constants


def prepare_maxima_for_pvi(maxima_df: pd.DataFrame) -> pd.DataFrame:
    """Reproduce Notebook 07 unlinked-PV preparation with dataset-specific normalization."""
    df = ensure_time_alignment_columns(maxima_df)

    for col in ("lonpv", "latpv", "pv", "laplacian", "distance"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    required = ["dataset", "lonpv", "latpv", "pv", "laplacian"]
    missing = [col for col in required if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    df = df.dropna(subset=required).copy()
    df["pv_positive"] = df["pv"].clip(lower=0.0)
    df, _ = compute_normalized_components(df, groupby_col="dataset")
    return df


def compute_pvi_north(
    df: pd.DataFrame,
    x1: float = 1.0,
    x2: float = 5.5,
    pv_max: float | None = None,
    lat_min: float | None = None,
    lat_max: float | None = None,
    use_existing_components: bool = False,
) -> pd.DataFrame:
    """Compute ``PVI-NORTH``: ``PVI = I**x1 * N**x2``.

    Default exponents (``x1=1.0, x2=5.5``) correspond to the 06 UTC (T06) linked-PV
    specification from Notebook 06. Pass ``use_existing_components=True`` when ``I`` and ``N``
    were precomputed (e.g., via fixed constants or :func:`prepare_maxima_for_pvi`).
    """
    if use_existing_components and {"I", "N"}.issubset(df.columns):
        out = df.copy()
    else:
        out, _ = compute_normalized_components(
            df,
            pv_max=pv_max,
            lat_min=lat_min,
            lat_max=lat_max,
        )

    if out["I"].lt(0).any() or out["I"].gt(1).any():
        raise ValueError("I contains values outside [0, 1].")
    if out["N"].lt(0).any() or out["N"].gt(1).any():
        raise ValueError("N contains values outside [0, 1].")

    out["pvi_1"] = out["I"] ** x1
    # Explicitly deactivate northness when x2 is zero rather than relying on 0**0.
    if np.isclose(x2, 0.0):
        out["pvi_2"] = 1.0
    else:
        out["pvi_2"] = out["N"] ** x2

    out["pvi"] = out["pvi_1"] * out["pvi_2"]

    invalid = ~np.isfinite(out["pvi"])
    if invalid.any():
        raise ValueError(f"Produced {int(invalid.sum())} non-finite PVI values.")
    if out["pvi"].lt(0).any():
        raise ValueError("Produced negative PVI values.")

    return out


def aggregate_pvi_to_seasonal(
    data: pd.DataFrame,
    rain_df: pd.DataFrame,
    time_label: str = "T06",
    aggregation_key: str = "daily_max__seasonal_mean",
    rain_filter_mm: float | None = None,
    group_cols: Iterable[str] | None = None,
    datetime_season_index: bool = False,
) -> pd.DataFrame:
    """Aggregate 6-hourly PVI values to seasonal PVI and rainfall ratio ``R = M / C``.

    Reproduces the exact ``aggregate_pvi_to_seasonal`` behavior of Notebooks 06 and 07:
    - Aligns timestamps via ``date`` (``T00``) or ``06date`` (``T06``)
    - Filters to winter DJF months (Dec, Jan, Feb) on ``analysis_date``
    - Derives hydrological winter ``season`` from ``analysis_date``
    - Merges daily ``M`` and ``C`` rainfall on ``analysis_date == date``
    - Optionally filters days with ``M >= rain_filter_mm`` and ``C >= rain_filter_mm``
    - Outputs ``seasonal_pvi``, ``M``, ``C``, ``n_pvi_days``, ``n_maps``, and ``R``
    - Replaces ``+/-inf`` with ``NaN`` and drops seasons with missing ``seasonal_pvi`` or ``R``
    """
    if time_label not in TIME_DEFINITIONS:
        raise ValueError(f"Unknown time_label '{time_label}'. Expected one of {list(TIME_DEFINITIONS)}.")
    if aggregation_key not in AGGREGATION_SPECS:
        raise ValueError(
            f"Unknown aggregation_key '{aggregation_key}'. Expected one of {list(AGGREGATION_SPECS)}."
        )

    date_col = TIME_DEFINITIONS[time_label]
    spec = AGGREGATION_SPECS[aggregation_key]
    groups = list(group_cols) if group_cols is not None else []

    use = ensure_time_alignment_columns(data)
    use["analysis_date"] = pd.to_datetime(use[date_col])
    use = use[(use["analysis_date"].dt.month >= 12) | (use["analysis_date"].dt.month <= 2)].copy()
    use["season"] = assign_djf_season(use["analysis_date"]).astype(int)

    daily = (
        use.groupby(groups + ["analysis_date"], as_index=False)
        .agg(
            season=("season", "first"),
            daily_pvi=("pvi", spec["daily_agg"]),
            n_maps=("pvi", "count"),
        )
    )

    rain_clean = rain_df.loc[:, ["date", "M", "C"]].copy()
    rain_clean["date"] = pd.to_datetime(rain_clean["date"])
    daily = daily.merge(rain_clean, left_on="analysis_date", right_on="date", how="left")

    if rain_filter_mm is not None:
        daily = daily[(daily["M"] >= rain_filter_mm) & (daily["C"] >= rain_filter_mm)].copy()

    daily["R_daily"] = daily["M"] / daily["C"]
    daily = daily.replace([np.inf, -np.inf], np.nan)

    seasonal = (
        daily.groupby(groups + ["season"])
        .agg(
            seasonal_pvi=("daily_pvi", spec["seasonal_agg"]),
            M=("M", "sum"),
            C=("C", "sum"),
            n_pvi_days=("daily_pvi", "count"),
            n_maps=("n_maps", "sum"),
        )
    )
    seasonal["R"] = seasonal["M"] / seasonal["C"]
    seasonal = seasonal.replace([np.inf, -np.inf], np.nan)
    seasonal = seasonal.dropna(subset=["seasonal_pvi", "R"]).copy()

    if not groups and datetime_season_index:
        seasonal.index = pd.to_datetime(seasonal.index.astype(int).astype(str))
        return seasonal
    return seasonal.reset_index()
