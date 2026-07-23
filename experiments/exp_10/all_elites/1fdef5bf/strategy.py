from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, ZSCORE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack daily returns and turnover values for cross-sectional operations
    ret = panel["ret"].unstack("secid")
    value = panel["value"].unstack("secid")

    # Calculate Amihud illiquidity: absolute return per ruble of volume.
    # Add a small epsilon to the denominator to prevent division by zero and improve numerical stability.
    # This mitigates potential NaN propagation from exactly zero volume bars.
    illiq = ret.abs() / (value + 1e-9) # Amihud illiquidity: |return| / value, +epsilon for stability

    # Apply a time-series mean to smooth the illiquidity over a tunable window.
    # This helps capture the sustained illiquidity rather than daily spikes.
    # 'window_illiq_mean' is an adaptive parameter for the rolling mean.
    window_illiq_mean = 21 # Tunable window for the illiquidity mean
    smoothed_illiq = TS_MEAN(illiq, window_illiq_mean)

    # Normalize the smoothed illiquidity cross-sectionally using Z-score.
    # This makes the factor values comparable across different securities on a given day,
    # and helps highlight relative illiquidity within the universe.
    zscored_illiq = ZSCORE(smoothed_illiq)

    # Rank the Z-scored illiquidity. Higher rank means higher illiquidity.
    # The factor returns this rank, which implies longing higher illiquidity names.
    # The goal is to capture any illiquidity premium.
    return RANK(zscored_illiq)