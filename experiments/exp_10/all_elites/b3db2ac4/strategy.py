from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, ZSCORE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack the 'turnover' column to get a wide DataFrame (dates x securities).
    # 'Turnover' (volume / shares outstanding) is used as it directly measures
    # the daily turnover ratio, which can be a strong indicator of liquidity
    # shocks or abnormal trading activity, potentially more robust than absolute 'value'.
    feature = panel["turnover"].unstack("secid")

    # Calculate the surge as a ratio of short-term mean 'turnover' to medium-term mean 'turnover'.
    # The short window (5 bars) captures immediate activity, while the medium window (21 bars)
    # captures a more recent baseline (approx. one trading month). This aims to identify
    # responsive, medium-term surges in trading activity.
    surge_ratio = TS_MEAN(feature, 5) / TS_MEAN(feature, 21)

    # Apply cross-sectional ZSCORE to standardize the surge ratio across securities.
    # This helps in creating a more robust and comparable signal by addressing
    # potential skewness or outliers in raw ratios.
    zscored_surge = ZSCORE(surge_ratio)

    # First, rank the standardized surge cross-sectionally. This normalizes the values
    # into a uniform distribution from 0 to 1, making them comparable across assets.
    ranked_surge = RANK(zscored_surge)

    # Apply ZSCORE again after the initial rank to further normalize the distribution
    # of the ranked values. This can help to linearize the signal and potentially
    # improve its statistical properties for better predictive power.
    final_factor = ZSCORE(ranked_surge)

    # The final factor is a cross-sectional ranking of the double-standardized surge signal.
    # Higher values indicate a stronger relative surge in turnover, implying increased
    # attention or liquidity, which is hypothesized to predict future performance.
    return RANK(final_factor)