from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")  # дневные доходности бумаг
    value = panel["value"].unstack("secid")  # дневной оборот в рублях
    volume = panel["volume"].unstack("secid") # дневной объем в акциях

    # Tunable window lengths for illiquidity momentum
    ILLIQ_MOM_LONG_WINDOW = 120  # Tunable long window for illiquidity momentum, e.g., 6 months
    ILLIQ_MOM_SHORT_WINDOW = 30  # Tunable short window for illiquidity momentum, e.g., 1.5 months
    MIN_IQR = 1e-5  # Minimum Interquartile Range to prevent division by zero or extreme scaling
    ILLIQ_MOM_DIRECTION_SWITCH = 1 # Tunable parameter to switch illiquidity momentum direction: 1 for long-short, -1 for short-long
    ILLIQ_WEIGHT_VOLUME = 0.5 # Tunable parameter for weighting value-based vs. volume-based illiquidity

    # Calculate Amihud illiquidity components: |return| per ruble of value and |return| per share of volume
    # Handle division by zero by using .where(denominator > 0) to avoid infinite values.
    illiq_value_based = ret.abs() / value.where(value > 0)  # |доходность| на рубль оборота (защита от нулевого оборота)
    illiq_volume_based = ret.abs() / volume.where(volume > 0) # |доходность| на акцию (защита от нулевого объема)

    # Combine value-based and volume-based illiquidity using a tunable weight.
    # This expands the definition of illiquidity, addressing the 'illiquidity_metric_definition' insight.
    illiq_unscaled = (illiq_value_based * (1 - ILLIQ_WEIGHT_VOLUME)) + (illiq_volume_based * ILLIQ_WEIGHT_VOLUME)

    # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
    # This makes the illiquidity metric more comparable across different periods and securities.
    # This addresses the 'scaling_factor_robustness' and 'epsilon_for_iqr' insights by making the scaling adaptive and more stable.
    iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
    # Ensure IQR is not zero or extremely small to prevent division by zero or excessive scaling.
    iqr = iqr.clip(lower=MIN_IQR)
    illiq = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization

    # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
    # Using tunable windows for long and short terms, and DECAYLINEAR for both to ensure consistent smoothing.
    # This addresses the 'window_length_tuning' and 'decay_linear_application' insights.
    long_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_LONG_WINDOW)  # Декайно-взвешенная средняя неликвидность за более долгий период
    short_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_SHORT_WINDOW)  # Декайно-взвешенная средняя неликвидность за короткий период

    # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
    # A positive value suggests illiquidity has increased over the long term relative to the short term.
    # This mechanism captures illiquidity trends, aiming for better predictive power.
    # The direction of the momentum is now tunable, addressing the 'illiquidity_momentum_direction' insight.
    illiq_mom = (long_term_illiq_mean - short_term_illiq_mean) * ILLIQ_MOM_DIRECTION_SWITCH

    # Rank the illiquidity momentum cross-sectionally. Higher rank implies stronger illiquidity increase,
    # which could potentially be associated with future underperformance or illiquidity premium.
    # Ranking ensures cross-sectional comparability.
    return RANK(illiq_mom)