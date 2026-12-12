"""Geographic, calendar, and geometric helper functions."""

from __future__ import annotations

import numpy as np
import pandas as pd

EARTH_RADIUS_KM = 6371.0


def haversine_km(lat1, lon1, lat2, lon2):
    """Compute great-circle distance in kilometers (supports scalars, arrays, and object-dtype Series)."""
    is_scalar = all(np.isscalar(v) for v in (lat1, lon1, lat2, lon2))
    if is_scalar:
        lat1_r, lon1_r, lat2_r, lon2_r = map(np.radians, [float(lat1), float(lon1), float(lat2), float(lon2)])
    else:
        lat1_r, lon1_r, lat2_r, lon2_r = [np.radians(np.asarray(v, dtype=float)) for v in (lat1, lon1, lat2, lon2)]
    dlon = lon2_r - lon1_r
    dlat = lat2_r - lat1_r
    a = np.clip(
        np.sin(dlat / 2.0) ** 2 + np.cos(lat1_r) * np.cos(lat2_r) * np.sin(dlon / 2.0) ** 2,
        0.0,
        1.0,
    )
    return EARTH_RADIUS_KM * 2.0 * np.arcsin(np.sqrt(a))


def assign_djf_season(dates) -> pd.Series:
    """Assign DJF hydrological winter season labels (Dec 1979 -> season 1980)."""
    dt = pd.to_datetime(dates)
    if isinstance(dt, pd.DatetimeIndex):
        return pd.Series(dt.year + (dt.month == 12).astype(int), index=dt)
    return dt.dt.year + (dt.dt.month == 12).astype(int)


def djf_day(date: pd.Timestamp) -> int:
    """Map a DJF calendar date to a compressed winter day index (Dec 1 = 0, Jan 1 = 31, Feb 1 = 62)."""
    if date.month == 12:
        return date.day - 1
    if date.month == 1:
        return 31 + date.day - 1
    if date.month == 2:
        return 62 + date.day - 1
    raise ValueError(f"Expected DJF date (month 12, 1, or 2); got month={date.month}.")


def set_direction(df: pd.DataFrame) -> np.ndarray:
    """Compute NW-alignment direction score in [0.5, 1.0] between cyclone center and linked PV maximum.

    Requires columns: ``lon``, ``lat``, ``lonpv``, ``latpv``, ``distance``.
    """
    lon = np.asarray(df["lon"], dtype=float)
    lat = np.asarray(df["lat"], dtype=float)
    lonpv = np.asarray(df["lonpv"], dtype=float)
    latpv = np.asarray(df["latpv"], dtype=float)
    dist = np.asarray(df["distance"], dtype=float)

    center_lons = lon / np.cos(np.radians(lat))
    pv_lons = lonpv / np.cos(np.radians(latpv))
    denom = np.sqrt(2.0 * ((latpv - lat) ** 2 + (pv_lons - center_lons) ** 2))
    with np.errstate(divide="ignore", invalid="ignore"):
        direction = (latpv - lat - pv_lons + center_lons) / denom
    direction = np.where(dist == 0, 1.0, direction)
    return (direction + 3.0) / 4.0
