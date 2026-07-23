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
    volume = panel["volume"].unstack("secid") # дневной объем в штуках, re-introduced for volume surge

    # Tunable decay lengths for illiquidity momentum
    # Parameterized decay window for the long-term illiquidity to allow optimization.
    # Addressing 'window_length_tuning' insight by making these parameters tunable.
    # Expanded the upper bound of the long decay window to allow for smoother trends.
    ILLIQ_MOM_LONG_DECAY = optuna_helper.suggest_int("illiq_mom_long_decay", 90, 250)  # Tunable long-term decay window for illiquidity momentum
    # Expanded the short decay window range and added a step for finer optimization, addressing 'decay_window_range' rigidity.
    ILLIQ_MOM_SHORT_DECAY = optuna_helper.suggest_int("illiq_mom_short_decay", 10, 70, step=5)  # Tunable short-term decay window for illiquidity momentum

    # Tunable windows for volume surge, re-introduced to capture abnormal volume activity.
    VOL_SURGE_SHORT_WINDOW = optuna_helper.suggest_int("vol_surge_short_window", 10, 40) # Tunable short window for volume surge, to capture recent spikes
    VOL_SURGE_LONG_WINDOW = optuna_helper.suggest_int("vol_surge_long_window", 50, 100) # Tunable long window for volume surge, to establish a baseline

    # Calculate Amihud illiquidity: |return| per ruble of value (turnover).
    # This addresses the 'illiquidity_definition' and 'operator_choice' insights by using 'value' instead of 'volume'.
    # Handle division by zero by using .where(value > 0) to avoid infinite values.
    illiq_unscaled = ret.abs() / value.where(value > 0)  # |доходность| на оборот в рублях (защита от нулевого оборота)

    # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
    # This makes the illiquidity metric more comparable across different periods and securities.
    # This addresses the 'scaling_factor_robustness' insight by making the scaling adaptive instead of fixed.
    # This aligns with 'scaling_method_iqr' beneficial insight.
    iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
    # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is.
    # This addresses the 'iqr_zero_check' beneficial insight.
    iqr = iqr.where(iqr != 0, 1e-6)
    illiq = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization

    # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
    # Both long and short terms now use DECAYLINEAR for consistent smoothing, addressing 'decay_linear_application' insight.
    # Using tunable decay windows for both long and short terms, addressing 'window_length_tuning' insight.
    # This aligns with 'time_series_smoothing' beneficial insight.
    long_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_LONG_DECAY)  # Декайно-взвешенная средняя неликвидность за более долгий период
    short_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_SHORT_DECAY)  # Декайно-взвешенная средняя неликвидность за короткий период

    # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
    # A positive value suggests illiquidity has increased over the long term relative to the short term.
    # This mechanism captures illiquidity trends, aiming for better predictive power. This aligns with 'factor_mechanism' beneficial insight.
    illiq_mom = long_term_illiq_mean - short_term_illiq_mean

    # Calculate volume surge: short-term decaying average volume over long-term decaying average volume.
    # Re-introduced this factor to add another dimension of predictive power.
    short_term_volume = DECAYLINEAR(volume, VOL_SURGE_SHORT_WINDOW)
    long_term_volume = DECAYLINEAR(volume, VOL_SURGE_LONG_WINDOW)
    volume_surge_ratio = short_term_volume / long_term_volume.where(long_term_volume != 0, 1e-6) # Avoid division by zero

    # Combine illiquidity momentum and volume surge using Z-scoring
    # The combined factor uses the 'final_ranking_strategy' by applying ZSCORE before RANK.
    # This ensures both components contribute proportionally after normalization.
    combined_factor = ZSCORE(illiq_mom) + ZSCORE(volume_surge_ratio)

    # Rank the combined factor cross-sectionally. Higher rank implies stronger illiquidity increase and/or higher volume surge,
    # which could potentially be associated with future performance.
    return RANK(combined_factor)