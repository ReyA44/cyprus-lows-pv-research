"""Lightweight zero-data synthetic demonstration of the PVI-NORTH and trend pipeline.

Run from the repository root:
    python examples/demo_pvi_pipeline.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.pvi import (
    aggregate_pvi_to_seasonal,
    compute_normalized_components,
    compute_pvi_north,
    fit_normalization_constants,
    prepare_low_event_data,
)
from src.stats import trend_stats


def build_synthetic_djf_dataset(
    start_season: int = 2005,
    end_season: int = 2024,
    seed: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Generate a synthetic 6-hourly linked-PV table and matching daily M/C rainfall."""
    rng = np.random.default_rng(seed)
    pv_rows = []
    rain_rows = []

    for season in range(start_season, end_season + 1):
        # Seasonal forcing drives northerly strong PV and higher mountain/coast ratio R
        seasonal_signal = rng.normal(0.0, 1.0)
        dates = pd.date_range(f"{season - 1}-12-01", f"{season}-02-28", freq="D")

        for day in dates:
            c_rain = float(max(0.0, rng.gamma(shape=1.5, scale=3.0)))
            ratio_factor = np.clip(1.25 + 0.12 * seasonal_signal + rng.normal(0, 0.15), 0.5, 2.5)
            rain_rows.append({"date": day, "M": c_rain * ratio_factor, "C": c_rain})

            # ~50% of winter days have a linked Cyprus Low + upper-level PV maximum
            if rng.random() < 0.5:
                for hour in (0, 6, 12, 18):
                    ts = day + pd.Timedelta(hours=hour)
                    pv_val = float(np.clip(rng.normal(4.5 + 0.5 * seasonal_signal, 1.5), 0.2, 11.0))
                    lat_val = float(np.clip(rng.normal(39.0 + 1.5 * seasonal_signal, 3.0), 31.0, 51.0))
                    pv_rows.append(
                        {
                            "time": ts,
                            "linked_pv_exists": 1,
                            "pv": pv_val,
                            "latpv": lat_val,
                            "lonpv": float(rng.uniform(28.0, 42.0)),
                            "laplacian": float(-abs(rng.normal(1.5, 0.6))),
                        }
                    )

    low_df = pd.DataFrame(pv_rows).set_index("time")
    rain_df = pd.DataFrame(rain_rows)
    return low_df, rain_df


def main() -> None:
    raw_lows, raw_rain = build_synthetic_djf_dataset()
    df_b, rain_b = prepare_low_event_data(raw_lows, raw_rain)
    constants = fit_normalization_constants(df_b)
    df_norm, _ = compute_normalized_components(
        df_b,
        pv_max=constants["pv_max"],
        lat_min=constants["lat_min"],
        lat_max=constants["lat_max"],
    )
    scored = compute_pvi_north(df_norm, x1=1.00, x2=5.50, use_existing_components=True)

    seasonal = aggregate_pvi_to_seasonal(
        scored,
        rain_b,
        time_label="T06",
        aggregation_key="daily_max__seasonal_mean",
    )

    rho, p_val = spearmanr(seasonal["seasonal_pvi"], seasonal["R"])
    pvi_trend = trend_stats(seasonal["seasonal_pvi"], seasonal["season"])
    r_trend = trend_stats(seasonal["R"], seasonal["season"])

    print("=== Synthetic PVI-NORTH Pipeline Demo (no external data required) ===")
    print(f"Prepared 6-hourly linked PV rows: {len(df_b):,}")
    print(f"Seasons evaluated:                {len(seasonal)} ({seasonal['season'].min()}–{seasonal['season'].max()})")
    print(f"Fixed normalization constants:    pv_max={constants['pv_max']:.2f}, lat=[{constants['lat_min']:.2f}, {constants['lat_max']:.2f}]")
    print(f"Spearman(seasonal_pvi, R):        rho={rho:.3f} (p={p_val:.4f})")
    print(f"PVI trend (Theil-Sen / MK):       slope={pvi_trend['sen_slope']:.5f}/season, MK p={pvi_trend['mk_p']:.4f} ({pvi_trend['mk_trend']})")
    print(f"R   trend (Theil-Sen / MK):       slope={r_trend['sen_slope']:.5f}/season, MK p={r_trend['mk_p']:.4f} ({r_trend['mk_trend']})")


if __name__ == "__main__":
    main()
