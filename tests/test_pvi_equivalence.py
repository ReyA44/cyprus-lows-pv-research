"""Exact numerical equivalence checks comparing src/pvi.py against notebooks_legacy/06 and 07.

Marked ``local_data``: excluded from lightweight CI via ``pytest -m "not local_data"``.
When run with ``pytest -m local_data``, missing local inputs cause explicit test failures
rather than silent skips.
"""

import pandas as pd
import pytest
from scipy.stats import spearmanr

from src.data_io import load_rain, resolve_data_dir
from src.pvi import (
    aggregate_pvi_to_seasonal,
    compute_normalized_components,
    compute_pvi_north,
    fit_normalization_constants,
    prepare_low_event_data,
    prepare_maxima_for_pvi,
)
from src.stats import mann_kendall_test

DATA_DIR = resolve_data_dir()
LOW_EVENTS_PATH = DATA_DIR / "processed" / "lows_pipeline" / "3" / "s0F1979-2024.pkl"
RAIN_PATH = DATA_DIR / "Rain" / "rain.pkl"
UNLINKED_MAXIMA_PATH = (
    DATA_DIR
    / "processed"
    / "unlinked_pv_maxpv_comparison"
    / "UnlinkedPV_maxpv_v4_regional_and_focused_percentile_boxes_DJF_1980-2024_regional_vs_characterized_maxima.pkl"
)


@pytest.mark.local_data
def test_nb06_pvi_north_exact_equivalence():
    assert LOW_EVENTS_PATH.is_file(), f"Required local dataset missing: {LOW_EVENTS_PATH}"
    assert RAIN_PATH.is_file(), f"Required local dataset missing: {RAIN_PATH}"

    raw = pd.read_pickle(LOW_EVENTS_PATH)
    rain = pd.read_pickle(RAIN_PATH)

    df_b, rain_b = prepare_low_event_data(raw, rain)
    assert len(df_b) == 6553

    consts = fit_normalization_constants(df_b)
    df_norm, _ = compute_normalized_components(
        df_b,
        pv_max=consts["pv_max"],
        lat_min=consts["lat_min"],
        lat_max=consts["lat_max"],
    )

    # Notebook 06 anchor: PVI-NORTH T00 (x1=1.25, x2=7.25) -> rho=0.33610, p=0.02399, MK p=0.92984
    scored_t00 = compute_pvi_north(df_norm, x1=1.25, x2=7.25, use_existing_components=True)
    seas_t00 = aggregate_pvi_to_seasonal(
        scored_t00, rain_b, time_label="T00", aggregation_key="daily_max__seasonal_mean"
    )
    rho_t00, p_t00 = spearmanr(seas_t00["seasonal_pvi"], seas_t00["R"])
    mk_t00 = mann_kendall_test(seas_t00["seasonal_pvi"])
    assert len(seas_t00) == 45
    assert rho_t00 == pytest.approx(0.33610, abs=1e-5)
    assert p_t00 == pytest.approx(0.02399, abs=1e-5)
    assert mk_t00["p"] == pytest.approx(0.92984, abs=1e-5)

    # Notebook 06 anchor: PVI-NORTH T06 (x1=1.00, x2=5.50) -> rho=0.34269, p=0.02120, MK p=0.57712
    scored_t06 = compute_pvi_north(df_norm, x1=1.00, x2=5.50, use_existing_components=True)
    seas_t06 = aggregate_pvi_to_seasonal(
        scored_t06, rain_b, time_label="T06", aggregation_key="daily_max__seasonal_mean"
    )
    rho_t06, p_t06 = spearmanr(seas_t06["seasonal_pvi"], seas_t06["R"])
    mk_t06 = mann_kendall_test(seas_t06["seasonal_pvi"])
    assert len(seas_t06) == 45
    assert rho_t06 == pytest.approx(0.34269, abs=1e-5)
    assert p_t06 == pytest.approx(0.02120, abs=1e-5)
    assert mk_t06["p"] == pytest.approx(0.57712, abs=1e-5)


@pytest.mark.local_data
def test_nb07_fixed_pvi_north_exact_equivalence():
    assert UNLINKED_MAXIMA_PATH.is_file(), f"Required local dataset missing: {UNLINKED_MAXIMA_PATH}"
    assert RAIN_PATH.is_file(), f"Required local dataset missing: {RAIN_PATH}"

    maxima_all = pd.read_pickle(UNLINKED_MAXIMA_PATH)
    rain = load_rain(RAIN_PATH, end_date=None, require_djf=False)

    base = prepare_maxima_for_pvi(maxima_all)
    scored = compute_pvi_north(base, x1=1.00, x2=5.50, use_existing_components=True)
    seas = aggregate_pvi_to_seasonal(
        scored,
        rain,
        time_label="T06",
        aggregation_key="daily_max__seasonal_mean",
        group_cols=["dataset"],
    )

    focused = seas[seas["dataset"] == "focused_q15_q85"]
    regional = seas[seas["dataset"] == "regional_PV"]

    rho_f, p_f = spearmanr(focused["seasonal_pvi"], focused["R"])
    rho_r, p_r = spearmanr(regional["seasonal_pvi"], regional["R"])

    # Notebook 07 anchors: focused_q15_q85 rho=0.3603 (p=0.0150), regional_PV rho=0.2333 (p=0.1229)
    assert rho_f == pytest.approx(0.3603, abs=1e-4)
    assert p_f == pytest.approx(0.0150, abs=1e-4)
    assert rho_r == pytest.approx(0.2333, abs=1e-4)
    assert p_r == pytest.approx(0.1229, abs=1e-4)
