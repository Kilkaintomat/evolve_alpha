from __future__ import annotations

import pandas as pd

from helper import DECAYLINEAR, RANK, ZSCORE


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

    # Tunable decay lengths for illiquidity momentum (window_length_tuning)
    # Parameterized decay window for the long-term illiquidity to allow optimization.
    ILLIQ_MOM_LONG_DECAY = optuna_helper.suggest_int("illiq_mom_long_decay", 90, 180) # Tunable long-term decay window for illiquidity momentum, expanded range
    ILLIQ_MOM_SHORT_DECAY = optuna_helper.suggest_int("illiq_mom_short_decay", 20, 60) # Tunable short-term decay window for illiquidity momentum, expanded range

    # Tunable clipping for the illiquidity scaling factor to prevent extreme values.
    ILLIQ_MOM_SCALING_FACTOR_CLIP = optuna_helper.suggest_float("illiq_mom_scaling_factor_clip", 1e-4, 1e-2)

    # Tunable choice for illiquidity metric (illiquidity_definition, operator_choice)
    # Allows switching between volume-based and value-based illiquidity.
    ILLIQ_METRIC_CHOICE = optuna_helper.suggest_categorical("illiq_metric_choice", ["volume", "value"])

    # Calculate Amihud illiquidity based on tunable choice.
    # Handle division by zero by using .where(denominator > 0).
    if ILLIQ_METRIC_CHOICE == "volume":
        # Volume-based illiquidity: |return| per share volume.
        # Divide volume by 1e6 to keep illiquidity values in a reasonable range.
        denominator = volume.where(volume > 0) / 1e6
    else: # ILLIQ_METRIC_CHOICE == "value"
        # Value-based illiquidity: |return| per ruble turnover.
        # Divide value by 1e9 to keep illiquidity values in a reasonable range (e.g., return per billion rubles).
        denominator = value.where(value > 0) / 1e9

    illiq_unscaled = ret.abs() / denominator  # Absolute return per (scaled) liquidity measure

    # Dynamically scale illiquidity by the inverse of its interquartile range (IQR).
    # This makes the illiquidity metric more comparable across different periods and securities.
    iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
    # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is.
    iqr = iqr.where(iqr != 0, 1e-6)
    
    # Clip the illiquidity scaling factor (1/iqr) to prevent extreme values from very small IQRs
    # This ensures stability in the illiquidity metric.
    scaling_factor = (1 / iqr).clip(upper=1/ILLIQ_MOM_SCALING_FACTOR_CLIP)
    illiq = illiq_unscaled * scaling_factor  # Scale illiquidity by 1/IQR for normalization

    # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
    # Both long and short terms now use DECAYLINEAR for consistent smoothing.
    # Using tunable decay windows for both long and short terms.
    long_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_LONG_DECAY)  # Decayed average illiquidity over a longer period
    short_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_SHORT_DECAY)  # Decayed average illiquidity over a shorter period

    # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative).
    # A positive value suggests illiquidity has increased over the long term relative to the short term.
    # This mechanism captures illiquidity trends, aiming for better predictive power.
    illiq_mom = long_term_illiq_mean - short_term_illiq_mean

    # Normalize the illiquidity momentum using ZSCORE before ranking to ensure cross-sectional comparability
    # and consistency with other multi-factor blending approaches.
    return RANK(ZSCORE(illiq_mom))