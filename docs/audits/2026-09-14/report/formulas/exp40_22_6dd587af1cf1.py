from __future__ import annotations

import pandas as pd

from helper import SHIFT, SMA_CN, ZSCORE, RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary primitives for calculation
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")

    # Calculate the price midpoint to capture directional movement
    mid = (h + l) / 2
    # Use 10-bar window for momentum to capture consistent intraday trends
    mid_diff = mid - SHIFT(mid, 10)

    # Normalize components using RANK before interaction to mitigate outlier influence
    # This ensures high-volatility or high-volume bars don't skew the cross-section
    # excessively, improving signal robustness.
    range_norm = RANK(h - l)
    vol_norm = RANK(v)

    # Combine directional momentum with liquidity-adjusted range
    # Adding small epsilon to prevent division by zero in low-volume scenarios
    raw = mid_diff * range_norm / (vol_norm + 1e-9)

    # Smooth the factor with a reduced window (35) to increase responsiveness,
    # combating high autocorrelation observed in previous generations.
    # The decay parameter is tuned to 0.5 for stability.
    factor = SMA_CN(raw, 35, 0.5)

    # Apply cross-sectional ZSCORE to stabilize the factor distribution,
    # ensuring the final output is rank-neutral and distribution-stable.
    return ZSCORE(factor)