"""Core research utilities for Cyprus Lows, upper-level PV, and rainfall analysis."""

from .atmospheric import (
    calculate_3d_vorticity_avg,
    choose_pv_stats,
    is_polar,
    linked_pv_max,
    smooth_pv,
)
from .data_io import load_pv_path, load_rain, load_z_path, resolve_data_dir
from .geo import assign_djf_season, djf_day, haversine_km, set_direction
from .pvi import (
    AGGREGATION_SPECS,
    TIME_DEFINITIONS,
    aggregate_pvi_to_seasonal,
    compute_normalized_components,
    compute_pvi_north,
    ensure_time_alignment_columns,
    fit_normalization_constants,
    prepare_low_event_data,
    prepare_maxima_for_pvi,
)
from .stats import mann_kendall_test, simple_sen_slope, trend_stats

__all__ = [
    "AGGREGATION_SPECS",
    "TIME_DEFINITIONS",
    "aggregate_pvi_to_seasonal",
    "assign_djf_season",
    "calculate_3d_vorticity_avg",
    "choose_pv_stats",
    "compute_normalized_components",
    "compute_pvi_north",
    "djf_day",
    "ensure_time_alignment_columns",
    "fit_normalization_constants",
    "haversine_km",
    "is_polar",
    "linked_pv_max",
    "load_pv_path",
    "load_rain",
    "load_z_path",
    "mann_kendall_test",
    "prepare_low_event_data",
    "prepare_maxima_for_pvi",
    "resolve_data_dir",
    "set_direction",
    "simple_sen_slope",
    "smooth_pv",
    "trend_stats",
]
