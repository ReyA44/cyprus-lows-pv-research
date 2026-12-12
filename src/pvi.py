"""Potential Vorticity Index (PVI) normalization, calculation, and daily/seasonal aggregation."""

from __future__ import annotations

import numpy as np
import pandas as pd


def compute_normalized_components(
    df: pd.DataFrame,
    pv_max: float | None = None,
    lat_min: float | None = None,
    lat_max: float | None = None,
) -> tuple[pd.DataFrame, dict[str, float]]:
    """Compute normalized PV intensity ``I`` and direct northness ``N`` in [0, 1].

    Parameters
    ----------
    df : pd.DataFrame
        Must contain ``pv`` and ``latpv`` columns.
    pv_max, lat_min, lat_max : float, optional
        Fixed normalization constants (defaults to sample min/max when omitted).
    """
    out = df.copy()
    pv_pos = out["pv"].clip(lower=0.0)
    pv_norm_max = float(pv_pos.max()) if pv_max is None else float(pv_max)
    lat_lo = float(out["latpv"].min()) if lat_min is None else float(lat_min)
    lat_hi = float(out["latpv"].max()) if lat_max is None else float(lat_max)

    if pv_norm_max <= 0:
        raise ValueError("pv_max must be strictly positive.")
    if lat_hi <= lat_lo:
        raise ValueError("lat_max must be strictly greater than lat_min.")

    out["I"] = (pv_pos / pv_norm_max).clip(lower=0.0)
    out["N"] = ((out["latpv"] - lat_lo) / (lat_hi - lat_lo)).clip(0.0, 1.0)

    constants = {
        "pv_max": pv_norm_max,
        "lat_min": lat_lo,
        "lat_max": lat_hi,
    }
    return out, constants


def compute_pvi_north(
    df: pd.DataFrame,
    x1: float = 1.0,
    x2: float = 5.5,
    pv_max: float | None = None,
    lat_min: float | None = None,
    lat_max: float | None = None,
) -> pd.DataFrame:
    """Compute the final ``PVI-NORTH`` index: ``PVI = I**x1 * N**x2``.

    Default exponents (``x1=1.0, x2=5.5``) correspond to the 06 UTC (T06) optimal
    linked-PV specification from ``06_pvi_formula_development.ipynb``.
    """
    out, _ = compute_normalized_components(df, pv_max=pv_max, lat_min=lat_min, lat_max=lat_max)
    pvi_intensity = out["I"] ** x1
    pvi_northness = np.ones(len(out), dtype=float) if np.isclose(x2, 0.0) else out["N"] ** x2
    out["pvi"] = pvi_intensity * pvi_northness
    return out


def daily_from_6h(
    df6h: pd.DataFrame,
    rain: pd.DataFrame,
    value_col: str = "pvi",
    date_col: str | None = None,
    mm_cut: float = 0.0,
    months: tuple[int, ...] = (12, 1, 2),
) -> pd.DataFrame:
    """Aggregate 6-hourly index values to daily mean/max and merge Mountain (M) / Coastal (C) rain."""
    df = df6h.copy()
    if date_col is None:
        df["date"] = pd.to_datetime(df.index).normalize()
    else:
        df["date"] = pd.to_datetime(df[date_col]).dt.normalize()

    daily = (
        df.groupby("date", as_index=False)
        .agg(
            season=("season", "first"),
            value_mean=(value_col, "mean"),
            value_max=(value_col, "max"),
            n_maps=(value_col, "count"),
        )
    )
    daily = daily[daily["date"].dt.month.isin(months)].copy()

    rain_clean = rain.copy()
    rain_clean["date"] = pd.to_datetime(rain_clean["date"]).dt.normalize()
    daily = daily.merge(rain_clean[["date", "M", "C"]], on="date", how="left")

    if mm_cut > 0:
        daily = daily[(daily["M"] >= mm_cut) & (daily["C"] >= mm_cut)]

    daily["R"] = np.where(daily["C"] > 0, daily["M"] / daily["C"], np.nan)
    return daily.sort_values("date").set_index("date")


def to_seasonal(daily: pd.DataFrame) -> pd.DataFrame:
    """Aggregate daily index + precipitation rows into one row per DJF season."""
    seasonal = daily.groupby("season").agg(
        mean_daily_mean=("value_mean", "mean"),
        mean_daily_max=("value_max", "mean"),
        sum_daily_mean=("value_mean", "sum"),
        sum_daily_max=("value_max", "sum"),
        n_days=("value_max", "count"),
        M=("M", "sum"),
        C=("C", "sum"),
    )
    seasonal["R"] = seasonal["M"] / seasonal["C"]
    return seasonal.dropna(subset=["R"])
