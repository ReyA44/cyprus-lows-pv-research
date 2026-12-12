"""Data path builders and loaders for ERA5 NetCDF fields and precipitation records."""

from __future__ import annotations

import calendar
import os
from pathlib import Path
from typing import Union

import pandas as pd

PathLike = Union[str, Path]

DEFAULT_DATA_DIR = Path("/Users/admin/Public/research/Data")


def resolve_data_dir(default: PathLike = DEFAULT_DATA_DIR) -> Path:
    """Resolve the base research Data directory from ``RESEARCH_DATA_DIR`` or a fallback path."""
    env_dir = os.environ.get("RESEARCH_DATA_DIR")
    if env_dir:
        return Path(env_dir).expanduser()
    return Path(default)


def load_pv_path(month: int, year: int, base_path: PathLike) -> Path:
    """Return the expected path for a monthly sliced ERA5 320 K PV NetCDF file."""
    last_day = calendar.monthrange(int(year), int(month))[1]
    filename = f"CUTpv_6hrPTlev_reanalysis_ERA5_{year}-{month:02d}-01_{year}-{month:02d}-{last_day}.nc"
    return Path(base_path) / "pv" / filename


def load_z_path(month: int, year: int, base_path: PathLike) -> Path:
    """Return the expected path for a monthly sliced ERA5 925 hPa Z NetCDF file."""
    last_day = calendar.monthrange(int(year), int(month))[1]
    filename = f"CUTz_6hrPlev_reanalysis_ERA5_{year}-{month:02d}-01_{year}-{month:02d}-{last_day}.nc"
    return Path(base_path) / "z" / filename


def load_rain(
    path: PathLike,
    end_date: str | pd.Timestamp | None = "2024-02-29",
    require_djf: bool = True,
) -> pd.DataFrame:
    """Load Mountain (M) and Coastal (C) daily rainfall observations from pickle or Excel.

    Parameters
    ----------
    path : str or Path
        Path to ``rain.pkl`` or ``rain.xlsx``.
    end_date : str, pd.Timestamp, or None
        Inclusive upper date cutoff (default ``2024-02-29``). Pass ``None`` to disable filtering.
    require_djf : bool
        If True, validates that all retained observations fall in Dec, Jan, or Feb.
    """
    file_path = Path(path)
    suffix = file_path.suffix.lower()
    if suffix in {".pkl", ".pickle"}:
        df = pd.read_pickle(file_path)
    elif suffix in {".xlsx", ".xls"}:
        df = pd.read_excel(file_path)
    else:
        raise ValueError(f"Unsupported rain-data format: {suffix}")

    required = {"date", "M", "C"}
    missing = required.difference(df.columns)
    if missing:
        raise KeyError(f"Missing required rain columns: {sorted(missing)}")

    out = df.loc[:, ["date", "M", "C"]].copy()
    out["date"] = pd.to_datetime(out["date"])
    for col in ("M", "C"):
        out[col] = pd.to_numeric(out[col], errors="coerce")
    if end_date is not None:
        out = out.loc[out["date"] <= pd.Timestamp(end_date)]
    out = out.sort_values("date").reset_index(drop=True)

    if require_djf and (~out["date"].dt.month.isin([12, 1, 2])).any():
        raise ValueError("Rain source contains non-DJF dates.")

    return out
