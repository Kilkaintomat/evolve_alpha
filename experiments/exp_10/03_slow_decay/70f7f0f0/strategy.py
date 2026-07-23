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

    def suggest_categorical(self, name, choices):
        # For static execution, return the first choice.
        return choices[0]


# Instantiate the helper for parameter suggestions
optuna_helper = OptunaHelper()

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")  # Daily total returns for individual securities
    volume = panel["volume"].unstack("secid") # Daily volume in shares, used for illiquidity calculation
    value = panel["value"].unstack("secid") # Daily value in rubles, for alternative illiquidity calculation

    # Tunable decay lengths for illiquidity momentum (decay_window_tuning)
    # Parameterized decay window for the long-term illiquidity to allow optimization.
    ILLIQ_MOM_LONG_DECAY = optuna_helper.suggest_int("illiq_mom_long_decay", 90, 180) # Tunable long-term decay window for illiquidity momentum
    # Expanded the tunable range for short-term decay to allow exploration of faster smoothing (decay_window_tuning)
    ILLIQ_MOM_SHORT_DECAY = optuna_helper.suggest_int("illiq_mom_short_decay", 10, 50) # Tunable short-term decay window for illiquidity momentum

    # Tunable clipping for the illiquidity scaling factor to prevent extreme values.
    ILLIQ_MOM_SCALING_FACTOR_UPPER_CLIP = optuna_helper.suggest_float("illiq_mom_scaling_factor_upper_clip", 1e-4, 1e-2)
    # Introduced a tunable lower bound for the illiquidity scaling factor (scaling_factor_robustness)
    ILLIQ_MOM_SCALING_FACTOR_LOWER_CLIP = optuna_helper.suggest_float("illiq_mom_scaling_factor_lower_clip", 1e-7, 1e-5)

    # Tunable choice between volume and value for illiquidity calculation (illiquidity_definition)
    USE_VOLUME_FOR_ILLIQ = optuna_helper.suggest_categorical("use_volume_for_illiq", [True, False])

    # Calculate Amihud illiquidity: |return| per share volume or per ruble value.
    # Using a tunable parameter to choose between volume and value (illiquidity_definition).
    if USE_VOLUME_FOR_ILLIQ:
        # Divide by 1e6 to keep illiquidity values in a reasonable range (e.g., return per million shares).
        # Handle division by zero by using .where(volume > 0) to avoid infinite values. (division_by_zero_handling)
        illiq_base = volume.where(volume > 0) / 1e6
    else:
        # Divide by 1e6 to keep illiquidity values in a reasonable range (e.g., return per million rubles).
        # Handle division by zero by using .where(value > 0) to avoid infinite values.
        illiq_base = value.where(value > 0) / 1e6

    illiq_unscaled = ret.abs() / illiq_base

    # Dynamically scale illiquidity by the inverse of its interquartile range (IQR) (scaling_factor_robustness)
    # This makes the illiquidity metric more comparable across different periods and securities.
    iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
    # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is. (division_by_zero_handling)
    iqr = iqr.where(iqr != 0, ILLIQ_MOM_SCALING_FACTOR_LOWER_CLIP) # Use tunable lower clip for IQR handling
    
    # Clip the illiquidity scaling factor (1/iqr) to prevent extreme values from very small IQRs
    # This ensures stability in the illiquidity metric. (new_robustness_guard)
    scaling_factor = (1 / iqr).clip(upper=1/ILLIQ_MOM_SCALING_FACTOR_UPPER_CLIP, lower=1/ILLIQ_MOM_SCALING_FACTOR_LOWER_CLIP)
    illiq = illiq_unscaled * scaling_factor  # Scale illiquidity by 1/IQR for normalization

    # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
    # Both long and short terms now use DECAYLINEAR for consistent smoothing. (decay_linear_application)
    # Using tunable decay windows for both long and short terms. (decay_window_tuning)
    long_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_LONG_DECAY)  # Decayed average illiquidity over a longer period
    short_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_SHORT_DECAY)  # Decayed average illiquidity over a shorter period

    # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative).
    # A positive value suggests illiquidity has increased over the long term relative to the short term.
    # This mechanism captures illiquidity trends, aiming for better predictive power. (factor_interpretation)
    illiq_mom = long_term_illiq_mean - short_term_illiq_mean

    # Normalize the illiquidity momentum using ZSCORE before ranking to ensure cross-sectional comparability
    # and consistency with other multi-factor blending approaches. (normalization_strategy)
    return RANK(ZSCORE(illiq_mom))