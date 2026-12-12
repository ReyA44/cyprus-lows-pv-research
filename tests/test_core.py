"""Unit tests for core Cyprus Lows / PV / rainfall utilities."""

import numpy as np
import pandas as pd
import pytest

from src.atmospheric import choose_pv_stats
from src.data_io import load_pv_path, load_z_path
from src.geo import assign_djf_season, djf_day, haversine_km
from src.pvi import compute_normalized_components, compute_pvi_north
from src.stats import mann_kendall_test, simple_sen_slope, trend_stats


def test_haversine_known_distance():
    assert haversine_km(35.0, 36.0, 35.0, 36.0) == pytest.approx(0.0, abs=1e-9)
    # 1 degree of latitude is ~111.19 km
    assert haversine_km(35.0, 36.0, 36.0, 36.0) == pytest.approx(111.19, rel=1e-2)


def test_assign_djf_season_and_day():
    dates = pd.to_datetime(["1979-12-01", "1980-01-01", "1980-02-01"])
    seasons = assign_djf_season(dates)
    assert list(seasons) == [1980, 1980, 1980]
    assert [djf_day(d) for d in dates] == [0, 31, 62]


def test_path_builders():
    pv = load_pv_path(2, 2024, "/data/raw")
    z = load_z_path(12, 2023, "/data/raw")
    assert pv.name == "CUTpv_6hrPTlev_reanalysis_ERA5_2024-02-01_2024-02-29.nc"
    assert z.name == "CUTz_6hrPlev_reanalysis_ERA5_2023-12-01_2023-12-31.nc"


def test_mann_kendall_and_trend_stats():
    x = np.arange(1, 21, dtype=float)
    y = 2.0 * x + 5.0
    mk = mann_kendall_test(y)
    assert mk["trend"] == "increasing"
    assert mk["p"] < 0.001

    slope, intercept = simple_sen_slope(y, x)
    assert slope == pytest.approx(2.0)
    assert intercept == pytest.approx(5.0)

    stats = trend_stats(y, x)
    assert stats["n"] == 20
    assert stats["spearman_rho"] == pytest.approx(1.0)


def test_pvi_north_normalization():
    df = pd.DataFrame({"pv": [2.0, 4.0, 8.0], "latpv": [30.0, 40.0, 50.0]})
    norm_df, consts = compute_normalized_components(df)
    assert consts == {"pv_max": 8.0, "lat_min": 30.0, "lat_max": 50.0}
    assert norm_df["I"].tolist() == pytest.approx([0.25, 0.5, 1.0])
    assert norm_df["N"].tolist() == pytest.approx([0.0, 0.5, 1.0])

    scored = compute_pvi_north(df, x1=1.0, x2=2.0)
    assert scored["pvi"].tolist() == pytest.approx([0.0, 0.5 * 0.25, 1.0])


def test_choose_pv_stats_consensus():
    maxima = pd.DataFrame(
        {
            "lons": [30.0, 32.0, 32.0],
            "lats": [40.0, 42.0, 42.0],
            "pv": [8.0, 6.0, 6.0],
            "laplacian": [-2.0, -3.0, -3.0],
            "distance": [500.0, 200.0, 200.0],
        }
    )
    lon, lat, pv, lap, dist, idx, reason = choose_pv_stats(maxima, return_meta=True)
    assert idx == 1
    assert reason == "1_equals_2"
    assert (lon, lat, pv) == (32.0, 42.0, 6.0)
