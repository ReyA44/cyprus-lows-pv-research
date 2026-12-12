"""Atmospheric field calculations: geostrophic vorticity, PV smoothing, and local maxima linking."""

from __future__ import annotations

from typing import Optional

import numpy as np
import pandas as pd
from scipy.ndimage import gaussian_filter, maximum_filter, uniform_filter

from .geo import haversine_km

EARTH_OMEGA = 7.2921e-5  # rad / s


def calculate_3d_vorticity_avg(gph_data, alpha: int = 3):
    """Compute geostrophic vorticity and spatial alpha x alpha moving average (``vor3x3``).

    Expects an ``xarray.Dataset`` with dimensions ``(time, latitude, longitude)``
    containing a ``laplacian`` variable.
    """
    import xarray as xr

    scaling_factor = 100_000.0
    latitudes = np.radians(gph_data["latitude"])
    coriolis_f = 2.0 * EARTH_OMEGA * np.sin(latitudes)

    gph_data["vorticity"] = scaling_factor * gph_data["laplacian"] / coriolis_f
    gph_data["vor3x3"] = xr.DataArray(
        uniform_filter(gph_data["vorticity"].values, size=(1, alpha, alpha), mode="reflect"),
        dims=gph_data["vorticity"].dims,
        coords=gph_data["vorticity"].coords,
    )
    return gph_data


def smooth_pv(ds, sigma: float = 1.0):
    """Apply 2D Gaussian smoothing to ``pv`` and ``laplacian`` fields in an xarray Dataset."""
    import xarray as xr

    smoothed_pv = gaussian_filter(ds["pv"].values, sigma=sigma)
    smoothed_lap = gaussian_filter(ds["laplacian"].values, sigma=sigma)
    smoothed_ds = xr.Dataset(
        {"pv": (["latitude", "longitude"], smoothed_pv)},
        coords={"longitude": ds["longitude"], "latitude": ds["latitude"]},
    )
    smoothed_ds["laplacian"] = (["latitude", "longitude"], smoothed_lap)
    smoothed_ds.attrs = ds.attrs
    return smoothed_ds


def linked_pv_max(
    ds,
    center_longitude: float,
    center_latitude: float,
    cut: Optional[float],
    min_pv: float,
    max_lapl: float = 0.0,
    mask_type: str = "circle",
    box_bounds: Optional[dict] = None,
    max_lon: float = 45.0,
    filter_size: int = 5,
):
    """Detect local PV maxima inside a circular or rectangular search region.

    Parameters
    ----------
    ds : xarray.Dataset
        2D slice with ``pv`` and ``laplacian`` on ``(latitude, longitude)``.
    center_longitude, center_latitude : float
        Reference point (e.g., Cyprus Low center) for circular mask and distance calculation.
    cut : float or None
        Radius in degrees when ``mask_type='circle'``.
    min_pv : float
        Minimum PV threshold (in PVU or native units matching ``ds['pv']``).
    max_lapl : float
        Upper bound on Laplacian (negative for local maxima).
    mask_type : {'circle', 'box'}
        Search-area geometry.
    box_bounds : dict, optional
        Keys ``lon_min``, ``lon_max``, ``lat_min``, ``lat_max`` when ``mask_type='box'``.

    Returns
    -------
    tuple[bool | int, pd.DataFrame]
        Indicator and DataFrame with columns ``['lons', 'lats', 'pv', 'laplacian', 'distance']``.
    """
    if mask_type == "circle" and cut:
        circular_mask = (
            (ds["longitude"] - center_longitude) ** 2
            + (ds["latitude"] - center_latitude) ** 2
            <= cut ** 2
        )
        ds = ds.where(circular_mask, drop=True)
    elif mask_type == "box" and box_bounds:
        ds = ds.where(
            (ds["longitude"] >= box_bounds["lon_min"])
            & (ds["longitude"] <= box_bounds["lon_max"])
            & (ds["latitude"] >= box_bounds["lat_min"])
            & (ds["latitude"] <= box_bounds["lat_max"]),
            drop=True,
        )

    ds = ds.where(ds["longitude"] <= max_lon, drop=True)
    pv_array = np.nan_to_num(ds["pv"].values * 1_000_000_000.0, nan=0.0)
    laplacian_array = ds["laplacian"].values
    lon_array = ds["longitude"].values
    lat_array = ds["latitude"].values

    local_maxima = maximum_filter(pv_array, size=filter_size)
    maxima_mask = local_maxima == pv_array

    pv_masked = pv_array[maxima_mask] / 1_000_000_000.0
    if pv_masked.size == 0:
        return False, pd.DataFrame()

    laplacian_masked = laplacian_array[maxima_mask]
    lat_idx, lon_idx = np.nonzero(maxima_mask)

    df = pd.DataFrame(
        {
            "lons": lon_array[lon_idx],
            "lats": lat_array[lat_idx],
            "pv": pv_masked,
            "laplacian": laplacian_masked,
        }
    )
    df = df[(df["pv"] >= min_pv) & (df["laplacian"] <= max_lapl)].copy()
    df["distance"] = haversine_km(center_latitude, center_longitude, df["lats"], df["lons"])
    return 1, df


def is_polar(local_max_list: pd.DataFrame, majority: bool = True):
    """Classify candidate maxima by polar/subtropical heuristic used in linkage validation."""
    maxima = pd.DataFrame(
        columns=["lons", "lats", "pv", "laplacian", "distance"],
        index=["pv", "laplacian", "distance"],
    )
    if majority:
        for col in ["pv", "laplacian", "distance"]:
            ranked = local_max_list.sort_values(by=col, ascending=(col != "pv")).reset_index(drop=True)
            maxima.loc[col] = ranked.iloc[0]
    else:
        for col in ["pv", "laplacian", "distance"]:
            maxima.loc[col] = local_max_list.iloc[0]

    polar_votes = 0
    for col in ["pv", "laplacian", "distance"]:
        lon, lat, pv_val, _lap, _dist = maxima.loc[col].tolist()
        if (lon > 25 and lat >= 38) or (pv_val >= 6 and lon > 25):
            polar_votes += 1
    return (1, maxima) if polar_votes > 1 else (0, maxima)


def choose_pv_stats(maxima: pd.DataFrame, return_meta: bool = False):
    """Select the consensus PV maximum from a 3-row ranked candidate table.

    Rows are indexed ``0`` (strongest PV), ``1`` (sharpest Laplacian), ``2`` (nearest distance).
    Returns ``(lon, lat, pv, laplacian, distance)``, plus ``(chosen_idx, reason)`` if ``return_meta=True``.
    """

    def same(a: int, b: int) -> bool:
        return (maxima["lats"].iloc[a] == maxima["lats"].iloc[b]) and (
            maxima["lons"].iloc[a] == maxima["lons"].iloc[b]
        )

    if same(0, 1) and same(0, 2):
        chosen_idx, reason = 0, "all_3_same"
    elif same(0, 1):
        chosen_idx, reason = 0, "0_equals_1"
    elif same(0, 2):
        chosen_idx, reason = 0, "0_equals_2"
    elif same(1, 2):
        chosen_idx, reason = 1, "1_equals_2"
    else:
        chosen_idx, reason = 0, "default_rank0"

    out = (
        maxima["lons"].iloc[chosen_idx],
        maxima["lats"].iloc[chosen_idx],
        maxima["pv"].iloc[chosen_idx],
        maxima["laplacian"].iloc[chosen_idx],
        maxima["distance"].iloc[chosen_idx],
    )
    return out + (chosen_idx, reason) if return_meta else out
