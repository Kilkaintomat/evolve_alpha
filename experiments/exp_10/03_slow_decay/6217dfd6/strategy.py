from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, ZSCORE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack the 'value' column to get a wide DataFrame (dates x securities).
    # Using 'value' (ruble turnover) instead of 'volume' (shares traded) to capture
    # the financial impact of trading activity, which can be a stronger signal
    # for attention/liquidity shocks.
    val = panel["value"].unstack("secid")

    # Calculate the surge as a ratio of short-term mean value to long-term mean value.
    # This captures a 'volume shock' by comparing recent activity to a longer baseline.
    # The windows (5 and 49 bars) are kept consistent with the parent for now, but could be tuned.
    surge_ratio = TS_MEAN(val, 5) / TS_MEAN(val, 49)

    # Apply cross-sectional ZSCORE to standardize the surge ratio across securities.
    # This helps in creating a more robust and comparable signal before ranking,
    # addressing potential skewness or outliers in raw ratios.
    zscored_surge = ZSCORE(surge_ratio)

    # Rank the standardized surge cross-sectionally. Higher values indicate a stronger
    # positive surge in value, implying higher attention or liquidity inflow.
    return RANK(zscored_surge)