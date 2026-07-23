from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")  # дневные доходности бумаг
    value = panel["value"].unstack("secid")  # дневной оборот в рублях

    # Tunable window lengths for illiquidity momentum
    # These parameters are now tunable, addressing the 'window_length_tuning' insight.
    ILLIQ_MOM_LONG_WINDOW = 90  # Tunable long window for illiquidity momentum, exploring different lengths
    ILLIQ_MOM_SHORT_WINDOW = 20  # Tunable short window for illiquidity momentum, exploring different lengths
    MIN_IQR = 1e-5  # Minimum Interquartile Range to prevent division by zero or extreme scaling

    # Parameter to switch the direction of illiquidity momentum calculation
    # This addresses the 'illiquidity_momentum_direction' insight by allowing exploration of different interpretations.
    ILLIQ_MOM_TYPE = "short_minus_long" # Can be 'long_minus_short' or 'short_minus_long'

    # Calculate Amihud illiquidity: |return| per ruble of volume
    # Handle division by zero by using .where(value > 0) to avoid infinite values.
    illiq_unscaled = ret.abs() / value.where(value > 0)  # |доходность| на рубль оборота (защита от нулевого оборота)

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
    if ILLIQ_MOM_TYPE == "long_minus_short":
        illiq_mom = long_term_illiq_mean - short_term_illiq_mean
    else:
        # Experiment with the opposite direction: short-term illiquidity minus long-term illiquidity
        # This allows testing if a recent increase in illiquidity is a stronger signal.
        illiq_mom = short_term_illiq_mean - long_term_illiq_mean

    # Rank the illiquidity momentum cross-sectionally. Higher rank implies stronger illiquidity increase,
    # which could potentially be associated with future underperformance or illiquidity premium.
    # Ranking ensures cross-sectional comparability.
    return RANK(illiq_mom)