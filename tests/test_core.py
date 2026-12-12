"""Unit tests for core Cyprus Lows / PV / rainfall utilities."""

import numpy as np
import pandas as pd
import pytest

from src.atmospheric import choose_pv_stats
from src.data_io import load_pv_path, load_z_path, resolve_data_dir
from src.geo import assign_djf_season, djf_day, haversine_km
from src.pvi import (
    aggregate_pvi_to_seasonal,
    compute_normalized_components,
    compute_pvi_north,
    fit_normalization_constants,
    prepare_low_event_data,
    prepare_maxima_for_pvi,
)
from src.stats import mann_kendall_test, simple_sen_slope, trend_stats


def test_haversine_known_distance():
    assert haversine_km(35.0, 36.0, 35.0, 36.0) == pytest.approx(0.0, abs=1e-9)
    assert haversine_km(35.0, 36.0, 36.0, 36.0) == pytest.approx(111.19, rel=1e-2)


def test_assign_djf_season_and_day():
    dates = pd.to_datetime(["1979-12-01", "1980-01-01", "1980-02-01"])
    seasons = assign_djf_season(dates)
    assert list(seasons) == [1980, 1980, 1980]
    assert [djf_day(d) for d in dates] == [0, 31, 62]


def test_path_builders_and_env_override(monkeypatch, tmp_path):
    pv = load_pv_path(2, 2024, "/data/raw")
    z = load_z_path(12, 2023, "/data/raw")
    assert pv.name == "CUTpv_6hrPTlev_reanalysis_ERA5_2024-02-01_2024-02-29.nc"
    assert z.name == "CUTz_6hrPlev_reanalysis_ERA5_2023-12-01_2023-12-31.nc"

    monkeypatch.setenv("RESEARCH_DATA_DIR", str(tmp_path))
    assert resolve_data_dir() == tmp_path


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


def test_prepare_low_event_data_filters_unlinked_and_invalid():
    idx = pd.to_datetime(["1979-12-01 00:00", "1979-12-01 06:00", "1979-12-01 12:00", "1979-12-01 18:00"])
    raw = pd.DataFrame(
        {
            "linked_pv_exists": [1, 0, 1, 1],
            "pv": [5.0, 6.0, np.nan, 4.0],
            "latpv": [40.0, 42.0, 41.0, 45.0],
            "lonpv": [35.0, 35.0, 35.0, 36.0],
            "laplacian": [-2.0, -1.0, -3.0, -1.5],
        },
        index=idx,
    )
    rain = pd.DataFrame({"date": ["1979-12-01"], "M": [10.0], "C": [5.0]})

    df_clean, rain_clean = prepare_low_event_data(raw, rain)
    assert len(df_clean) == 2
    assert list(df_clean["pv_positive"]) == [5.0, 4.0]
    assert list(df_clean["sharpness"]) == [2.0, 1.5]
    # 1979-12-01 00:00 shifts back to 1979-11-30 under 06date
    assert df_clean["06date"].iloc[0] == pd.Timestamp("1979-11-30")
    assert df_clean["06date"].iloc[1] == pd.Timestamp("1979-12-01")
    assert rain_clean["M"].iloc[0] == 10.0


def test_pvi_north_fixed_constants_and_capping():
    dev = pd.DataFrame({"pv": [2.0, 4.0, 8.0], "latpv": [30.0, 40.0, 50.0]})
    consts = fit_normalization_constants(dev)
    assert consts == {"pv_max": 8.0, "lat_min": 30.0, "lat_max": 50.0, "lat_range": 20.0}

    # Test value above pv_max is capped at 1.0
    ext = pd.DataFrame({"pv": [12.0, 4.0], "latpv": [55.0, 40.0]})
    norm_df, _ = compute_normalized_components(
        ext,
        pv_max=consts["pv_max"],
        lat_min=consts["lat_min"],
        lat_max=consts["lat_max"],
    )
    assert norm_df["I"].tolist() == pytest.approx([1.0, 0.5])
    assert norm_df["N"].tolist() == pytest.approx([1.0, 0.5])

    scored = compute_pvi_north(ext, x1=1.0, x2=2.0, pv_max=8.0, lat_min=30.0, lat_max=50.0)
    assert scored["pvi"].tolist() == pytest.approx([1.0, 0.5 * 0.25])

    # x2=0 deactivates northness cleanly even when N=0
    zero_n = pd.DataFrame({"pv": [4.0, 8.0], "latpv": [30.0, 50.0]})
    scored_x2_0 = compute_pvi_north(zero_n, x1=1.0, x2=0.0, pv_max=8.0, lat_min=30.0, lat_max=50.0)
    assert scored_x2_0["pvi"].tolist() == pytest.approx([0.5, 1.0])


def test_prepare_maxima_for_pvi_dataset_grouped_and_seasonal_agg():
    idx = pd.to_datetime(
        [
            "1979-12-01 00:00",  # T06 shifts to Nov 30 (excluded from DJF!)
            "1979-12-01 12:00",
            "1980-01-15 06:00",
            "1980-01-15 18:00",
        ]
    )
    maxima = pd.DataFrame(
        {
            "dataset": ["A", "A", "A", "A"],
            "lonpv": [34.0, 35.0, 36.0, 37.0],
            "latpv": [35.0, 40.0, 45.0, 45.0],
            "pv": [4.0, 6.0, 8.0, 2.0],
            "laplacian": [-1.0, -2.0, -3.0, -1.0],
        },
        index=idx,
    )
    rain = pd.DataFrame(
        {
            "date": pd.to_datetime(["1979-12-01", "1980-01-15"]),
            "M": [20.0, 10.0],
            "C": [10.0, 5.0],
        }
    )

    prepped = prepare_maxima_for_pvi(maxima)
    scored = compute_pvi_north(prepped, x1=1.0, x2=1.0, use_existing_components=True)

    seas_t00 = aggregate_pvi_to_seasonal(scored, rain, time_label="T00", group_cols=["dataset"])
    seas_t06 = aggregate_pvi_to_seasonal(scored, rain, time_label="T06", group_cols=["dataset"])

    assert list(seas_t00.columns) == ["dataset", "season", "seasonal_pvi", "M", "C", "n_pvi_days", "n_maps", "R"]
    assert seas_t00["n_maps"].iloc[0] == 4
    # T06 drops 1979-12-01 00:00 (which maps to Nov 30), leaving 3 maps
    assert seas_t06["n_maps"].iloc[0] == 3
    assert seas_t06["n_pvi_days"].iloc[0] == 2
    assert seas_t06["R"].iloc[0] == pytest.approx(30.0 / 15.0)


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
