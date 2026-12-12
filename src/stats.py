"""Non-parametric trend and correlation diagnostics (Mann-Kendall, Theil-Sen, Spearman)."""

from __future__ import annotations

import numpy as np
from scipy.stats import norm, spearmanr, theilslopes


def mann_kendall_test(values, alpha: float = 0.05) -> dict:
    """Two-sided Mann-Kendall trend test with tie correction."""
    y = np.asarray(values, dtype=float)
    y = y[np.isfinite(y)]
    n = len(y)
    if n < 2:
        return {"S": np.nan, "z": np.nan, "p": np.nan, "trend": "insufficient data"}

    s = 0.0
    for i in range(n - 1):
        s += np.sign(y[i + 1 :] - y[i]).sum()

    _, tie_counts = np.unique(y, return_counts=True)
    tie_counts = tie_counts[tie_counts > 1]
    var_s = (
        n * (n - 1) * (2 * n + 5)
        - np.sum(tie_counts * (tie_counts - 1) * (2 * tie_counts + 5))
    ) / 18.0

    if var_s == 0:
        z = 0.0
    elif s > 0:
        z = (s - 1.0) / np.sqrt(var_s)
    elif s < 0:
        z = (s + 1.0) / np.sqrt(var_s)
    else:
        z = 0.0

    p = float(2.0 * norm.sf(abs(z)))
    if p < alpha:
        trend = "increasing" if z > 0 else "decreasing"
    else:
        trend = "no trend"

    return {"S": float(s), "z": float(z), "p": p, "trend": trend}


def simple_sen_slope(y, x=None) -> tuple[float, float]:
    """Return ``(sen_slope, sen_intercept)`` via Theil-Sen estimator on finite pairs."""
    y_arr = np.asarray(y, dtype=float)
    x_arr = np.arange(len(y_arr), dtype=float) if x is None else np.asarray(x, dtype=float)
    valid = np.isfinite(x_arr) & np.isfinite(y_arr)
    if valid.sum() < 2:
        return float("nan"), float("nan")
    slope, intercept, _, _ = theilslopes(y_arr[valid], x_arr[valid])
    return float(slope), float(intercept)


def trend_stats(y, x=None, alpha: float = 0.05) -> dict:
    """Compute Theil-Sen slope/CI, Mann-Kendall p-value/direction, and Spearman correlation."""
    y_arr = np.asarray(y, dtype=float)
    x_arr = np.arange(len(y_arr), dtype=float) if x is None else np.asarray(x, dtype=float)
    valid = np.isfinite(x_arr) & np.isfinite(y_arr)
    x_v, y_v = x_arr[valid], y_arr[valid]
    if len(y_v) < 2:
        raise ValueError("At least two finite observations are required for trend analysis.")

    sen_slope, sen_intercept, sen_low, sen_high = theilslopes(y_v, x_v)
    mk = mann_kendall_test(y_v, alpha=alpha)
    rho, spearman_p = spearmanr(x_v, y_v)

    return {
        "n": int(len(y_v)),
        "sen_slope": float(sen_slope),
        "sen_intercept": float(sen_intercept),
        "sen_low": float(sen_low),
        "sen_high": float(sen_high),
        "mk_p": float(mk["p"]),
        "mk_trend": mk["trend"],
        "spearman_rho": float(rho),
        "spearman_p": float(spearman_p),
    }
