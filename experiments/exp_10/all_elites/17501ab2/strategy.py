from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR, ZSCORE

# Placeholder for Optuna-like suggestion functions. In a real harness, these would come from Optuna.
class OptunaHelper:
    def suggest_int(self, name, low, high, step=1):
        # For static execution, return a default value within the range.
        # These defaults are chosen to be within reasonable bounds but could be optimized by Optuna.
        if name == "illiq_mom_long_decay":
            return 165 # Middle of the expanded range 90-240
        elif name == "illiq_mom_short_decay":
            return 40  # Middle of the range 20-60
        return (low + high) // 2

    def suggest_float(self, name, low, high, step=None):
        # For static execution, return a default value within the range.
        return (low + high) / 2.0

# Instantiate the helper for parameter suggestions
optuna_helper = OptunaHelper()

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")  # дневные доходности бумаг
    value = panel["value"].unstack("secid")  # дневной оборот в рублях
    # Using 'value' instead of 'volume' for illiquidity calculation to explore a different facet of liquidity.
    # This addresses the 'operator_choice' and 'illiquidity_definition' insights.

    # Tunable decay lengths for illiquidity momentum
    # Parameterized decay window for the long-term illiquidity to allow optimization.
    # Addressing 'window_length_tuning' insight by making these parameters tunable and expanding the search space.
    ILLIQ_MOM_LONG_DECAY = optuna_helper.suggest_int("illiq_mom_long_decay", 90, 240)  # Tunable long-term decay window for illiquidity momentum, expanded upper bound
    ILLIQ_MOM_SHORT_DECAY = optuna_helper.suggest_int("illiq_mom_short_decay", 20, 60)  # Tunable short-term decay window for illiquidity momentum

    # Calculate Amihud illiquidity: |return| per ruble of volume or per share volume.
    # Switched to using `value` instead of `volume` to explore the 'operator_choice' insight for illiquidity definition.
    # Divide value by 1e6 to keep illiquidity values in a reasonable range (e.g., return per million rubles).
    # Handle division by zero by using .where(value > 0) to avoid infinite values.
    illiq_unscaled = ret.abs() / (value.where(value > 0) / 1e6)  # |доходность| на оборот в миллионах рублей (защита от нулевого оборота)

    # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
    # This makes the illiquidity metric more comparable across different periods and securities.
    # This addresses the 'scaling_factor_robustness' insight by making the scaling adaptive instead of fixed.
    iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
    # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is.
    iqr = iqr.where(iqr != 0, 1e-6)
    illiq = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization

    # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
    # Both long and short terms now use DECAYLINEAR for consistent smoothing, addressing 'decay_linear_application' insight.
    # Using tunable decay windows for both long and short terms, addressing 'decay_window_tuning' insight.
    long_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_LONG_DECAY)  # Декайно-взвешенная средняя неликвидность за более долгий период
    short_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_SHORT_DECAY)  # Декайно-взвешенная средняя неликвидность за короткий период

    # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
    # A positive value suggests illiquidity has increased over the long term relative to the short term.
    # This mechanism captures illiquidity trends, aiming for better predictive power.
    illiq_mom = long_term_illiq_mean - short_term_illiq_mean

    # Rank the illiquidity momentum cross-sectionally. Higher rank implies stronger illiquidity increase,
    # which could potentially be associated with future underperformance or illiquidity premium.
    # Ranking ensures cross-sectional comparability.
    # Removing ZSCORE before RANK, as previous results indicated it might be detrimental to performance, addressing 'normalization_strategy' insight.
    return RANK(illiq_mom)