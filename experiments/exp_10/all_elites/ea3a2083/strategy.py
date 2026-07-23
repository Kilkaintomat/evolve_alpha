from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR, ZSCORE

# Placeholder for Optuna-like suggestion functions. In a real harness, these would come from Optuna.
class OptunaHelper:
    def suggest_int(self, name, low, high, step=1):
        # For static execution, return a default value within the range.
        return (low + high) // 2

    def suggest_float(self, name, low, high, step=None):
        # For static execution, return a default value within the range.
        return (low + high) / 2.0

# Instantiate the helper for parameter suggestions
optuna_helper = OptunaHelper()

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")  # дневные доходности бумаг
    value = panel["value"].unstack("secid")  # дневной оборот в рублях
    volume = panel["volume"].unstack("secid") # дневной объем в штуках, для альтернативной метрики неликвидности

    # Tunable decay lengths for illiquidity momentum
    # Parameterized decay window for the long-term illiquidity to allow optimization.
    # Addressing 'window_length_tuning' insight by making these parameters tunable.
    ILLIQ_MOM_LONG_DECAY = optuna_helper.suggest_int("illiq_mom_long_decay", 90, 180)  # Tunable long-term decay window for illiquidity momentum
    ILLIQ_MOM_SHORT_DECAY = optuna_helper.suggest_int("illiq_mom_short_decay", 20, 60)  # Tunable short-term decay window for illiquidity momentum

    # Calculate Amihud illiquidity: |return| per ruble of volume or per share volume.
    # Trying an alternative definition using `volume` instead of `value` to explore 'operator_choice' insight.
    # Divide volume by 1e6 to keep illiquidity values in a reasonable range (e.g., return per million shares).
    # Handle division by zero by using .where(volume > 0) to avoid infinite values.
    illiq_volume_unscaled = ret.abs() / (volume.where(volume > 0) / 1e6)  # |доходность| на объем в миллионах штук (защита от нулевого объема)
    # Introduce a value-based illiquidity to diversify the signal, addressing 'operator_choice' and 'illiquidity_definition'.
    illiq_value_unscaled = ret.abs() / (value.where(value > 0) / 1e6) # |доходность| на оборот в миллионах рублей (защита от нулевого оборота)

    # Combine volume and value-based illiquidity metrics for a more robust signal.
    # This addresses the 'operator_choice' and 'illiquidity_definition' insights by using a blended approach.
    illiq_unscaled = (illiq_volume_unscaled + illiq_value_unscaled) / 2

    # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
    # This makes the illiquidity metric more comparable across different periods and securities.
    # This addresses the 'scaling_factor_robustness' insight by making the scaling adaptive instead of fixed.
    iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
    # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is.
    iqr = iqr.where(iqr != 0, 1e-6)
    illiq = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization

    # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
    # Both long and short terms now use DECAYLINEAR for consistent smoothing, addressing 'decay_linear_application' insight.
    # Using tunable decay windows for both long and short terms, addressing 'window_length_tuning' insight.
    long_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_LONG_DECAY)  # Декайно-взвешенная средняя неликвидность за более долгий период
    short_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_SHORT_DECAY)  # Декайно-взвешенная средняя неликвидность за короткий период

    # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
    # A positive value suggests illiquidity has increased over the long term relative to the short term.
    # This mechanism captures illiquidity trends, aiming for better predictive power.
    illiq_mom = long_term_illiq_mean - short_term_illiq_mean

    # Rank the illiquidity momentum cross-sectionally. Higher rank implies stronger illiquidity increase,
    # which could potentially be associated with future underperformance or illiquidity premium.
    # Ranking ensures cross-sectional comparability. Then apply ZSCORE for normalization.
    # This addresses the 'normalization_strategy' insight by swapping the order of RANK and ZSCORE.
    return ZSCORE(RANK(illiq_mom))