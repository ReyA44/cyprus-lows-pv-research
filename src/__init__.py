"""Core research utilities for Cyprus Lows, upper-level PV, and rainfall analysis."""

from .atmospheric import (
    calculate_3d_vorticity_avg,
    choose_pv_stats,
    is_polar,
    linked_pv_max,
    smooth_pv,
)
from .data_io import load_pv_path, load_rain, load_z_path
from .geo import assign_djf_season, djf_day, haversine_km, set_direction
from .pvi import (
    compute_normalized_components,
    compute_pvi_north,
    daily_from_6h,
    to_seasonal,
)
from .stats import mann_kendall_test, simple_sen_slope, trend_stats

__all__ = [
    "assign_djf_season",
    "calculate_3d_vorticity_avg",
    "choose_pv_stats",
    "compute_normalized_components",
    "compute_pvi_north",
    "daily_from_6h",
    "djf_day",
    "haversine_km",
    "is_polar",
    "linked_pv_max",
    "load_pv_path",
    "load_rain",
    "load_z_path",
    "mann_kendall_test",
    "set_direction",
    "simple_sen_slope",
    "smooth_pv",
    "to_seasonal",
    "trend_stats",
]
