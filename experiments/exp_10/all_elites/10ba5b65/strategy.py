from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")  # дневные доходности бумаг
    value = panel["value"].unstack("secid")  # дневной оборот в рублях
    volume = panel["volume"].unstack("secid") # дневной объем в штуках, для альтернативной метрики неликвидности

    # Tunable window lengths for illiquidity momentum
    ILLIQ_MOM_LONG_WINDOW = 90  # Tunable long window for illiquidity momentum, adjusted for potential optimization.
    ILLIQ_MOM_SHORT_WINDOW = 20  # Tunable short window for illiquidity momentum, adjusted for potential optimization.
    ILLIQ_SCALE_WINDOW = 60 # Tunable window for time-series standard deviation scaling of illiquidity.
    MIN_STD = 1e-6 # Minimum standard deviation to prevent division by zero or extreme scaling.

    # Calculate Amihud illiquidity: |return| per combined ruble of turnover and shares traded.
    # This combines 'value' and 'volume' as the denominator, addressing the illiquidity_metric_definition insight.
    # Volume is scaled by 1e3 to align its magnitude with value, assuming volume is in shares and value in rubles.
    denom = value.where(value > 0, 0) + (volume.where(volume > 0, 0) / 1e3) # Combined denominator, handling zero values
    illiq_unscaled = ret.abs() / denom.where(denom > 0) # |доходность| на комбинированный объем/стоимость

    # Dynamically scale illiquidity by the inverse of its time-series standard deviation.
    # This addresses the 'scaling_method' insight, providing a more robust, time-series-specific normalization.
    rolling_std = illiq_unscaled.rolling(window=ILLIQ_SCALE_WINDOW).std()
    # Ensure standard deviation is not zero or extremely small to prevent division by zero or excessive scaling.
    rolling_std = rolling_std.clip(lower=MIN_STD)
    illiq = illiq_unscaled / rolling_std  # Scale illiquidity by 1/std for normalization

    # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
    # Using tunable windows for long and short terms, and DECAYLINEAR for both to ensure consistent smoothing.
    # This addresses the 'window_length_tuning' and 'decay_linear_application' insights.
    long_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_LONG_WINDOW)  # Декайно-взвешенная средняя неликвидность за более долгий период
    short_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_SHORT_WINDOW)  # Декайно-взвешенная средняя неликвидность за короткий период

    # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
    # A positive value suggests illiquidity has increased over the long term relative to the short term.
    # This mechanism captures illiquidity trends, aiming for better predictive power.
    illiq_mom = long_term_illiq_mean - short_term_illiq_mean

    # Rank the illiquidity momentum cross-sectionally. Higher rank implies stronger illiquidity increase,
    # which could potentially be associated with future underperformance or illiquidity premium.
    # Ranking ensures cross-sectional comparability.
    return RANK(illiq_mom)