from __future__ import annotations

import pandas as pd

from helper import RANK, EMA, DELTA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")  # дневные доходности бумаг
    value = panel["value"].unstack("secid")  # дневной оборот в рублях
    usdrub = panel["usdrub"].unstack("secid") # курс доллар-рубль как макро-фактор

    # Tunable window lengths for illiquidity momentum
    # These parameters are now exposed for tuning to optimize signal responsiveness and stability.
    ILLIQ_MOM_LONG_WINDOW = 120  # Tunable long window for illiquidity momentum, e.g., 6 months
    ILLIQ_MOM_SHORT_WINDOW = 30  # Tunable short window for illiquidity momentum, e.g., 1.5 months
    USDRUB_TREND_WINDOW = 20 # Window for calculating the USDRUB trend

    # Calculate Amihud illiquidity: |return| per ruble of volume
    # Handle division by zero by using .where(value > 0) to avoid infinite values.
    illiq_unscaled = ret.abs() / value.where(value > 0)  # |доходность| на рубль оборота (защита от нулевого оборота)

    # Dynamically scale illiquidity by cross-sectional rank
    # This normalization method is more robust to outliers and varying distributions compared to 1/IQR scaling.
    illiq = RANK(illiq_unscaled)  # Scale illiquidity by rank for normalization

    # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
    # Using tunable windows for long and short terms.
    # Switched from DECAYLINEAR to EMA to explore a different smoothing characteristic, giving more weight to recent data.
    long_term_illiq_mean = EMA(illiq, ILLIQ_MOM_LONG_WINDOW)  # Экспоненциально-взвешенная средняя неликвидность за более долгий период
    # EMA for the short-term average introduces smoother, recency-biased weighting.
    short_term_illiq_mean = EMA(illiq, ILLIQ_MOM_SHORT_WINDOW)  # Экспоненциально-взвешенная средняя неликвидность за короткий период

    # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
    # A positive value suggests illiquidity has increased over the long term relative to the short term.
    # This mechanism captures illiquidity trends, aiming for better predictive power.
    illiq_mom = long_term_illiq_mean - short_term_illiq_mean

    # Calculate USDRUB daily returns for macro conditioning
    usdrub_returns = DELTA(usdrub, 1) / usdrub.shift(1)
    # Calculate a decay-weighted trend for USDRUB
    # Using DECAYLINEAR parameter for USDRUB to preserve existing successful macro conditioning.
    usdrub_trend = EMA(usdrub_returns, USDRUB_TREND_WINDOW)

    # Combine illiquidity momentum with the USDRUB trend
    # The combination is done by summing the illiquidity momentum and the USDRUB trend.
    # Both are Z-scored to ensure they contribute proportionally to the final factor.
    # This allows the macro environment to influence the illiquidity signal.
    # fillna(0) is used to handle potential NaN values in usdrub_trend before Zscoring.
    combined_factor = ZSCORE(illiq_mom) + ZSCORE(usdrub_trend.ffill().fillna(0))

    # Rank the combined factor cross-sectionally. Higher rank implies stronger illiquidity increase
    # and/or positive USDRUB trend, which could be associated with future performance.
    return RANK(combined_factor)