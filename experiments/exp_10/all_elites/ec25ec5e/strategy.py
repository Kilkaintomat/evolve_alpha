from __future__ import annotations

import pandas as pd

from helper import DECAYLINEAR, RANK, ZSCORE, EMA


# Placeholder for Optuna-like suggestion functions. In a real harness, these would come from Optuna.
class OptunaHelper:
    def suggest_int(self, name, low, high, step=1):
        # For static execution, return a default value within the range.
        # Defaulting to a sensible mid-range value for initial exploration.
        return (low + high) // 2

    def suggest_float(self, name, low, high, step=None):
        # For static execution, return a default value within the range.
        # Defaulting to a sensible mid-range value for initial exploration.
        return (low + high) / 2.0


# Instantiate the helper for parameter suggestions
optuna_helper = OptunaHelper()

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")  # Daily total returns for individual securities
    volume = panel["volume"].unstack("secid") # Daily volume in shares, used for illiquidity calculation
    turnover = panel["turnover"].unstack("secid") # Daily turnover ratio (volume / shares outstanding), for volume surge factor

    # ==================================================================================================================
    # Illiquidity Momentum Factor Calculation
    # ==================================================================================================================

    # Tunable decay lengths for illiquidity momentum (window_length_tuning)
    # Parameterized decay window for the long-term illiquidity to allow optimization.
    ILLIQ_MOM_LONG_DECAY = optuna_helper.suggest_int("illiq_mom_long_decay", 90, 150) # Tunable long-term decay window for illiquidity momentum
    ILLIQ_MOM_SHORT_DECAY = optuna_helper.suggest_int("illiq_mom_short_decay", 20, 40) # Tunable short-term decay window for illiquidity momentum

    # Tunable clipping for the illiquidity scaling factor to prevent extreme values.
    ILLIQ_MOM_SCALING_FACTOR_CLIP = optuna_helper.suggest_float("illiq_mom_scaling_factor_clip", 1e-4, 1e-2)

    # Calculate Amihud illiquidity: |return| per share volume.
    # Divide volume by 1e6 to keep illiquidity values in a reasonable range (e.g., return per million shares).
    # Handle division by zero by using .where(volume > 0) to avoid infinite values. (division_by_zero_handling)
    illiq_unscaled = ret.abs() / (volume.where(volume > 0) / 1e6)  # Absolute return per million shares (protects against zero volume)

    # Dynamically scale illiquidity by the inverse of its interquartile range (IQR) (scaling_factor_robustness)
    # This makes the illiquidity metric more comparable across different periods and securities.
    iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
    # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is. (division_by_zero_handling)
    iqr = iqr.where(iqr != 0, 1e-6)
    
    # Clip the illiquidity scaling factor (1/iqr) to prevent extreme values from very small IQRs
    # This ensures stability in the illiquidity metric. (new_robustness_guard)
    scaling_factor = (1 / iqr).clip(upper=1/ILLIQ_MOM_SCALING_FACTOR_CLIP)
    illiq = illiq_unscaled * scaling_factor  # Scale illiquidity by 1/IQR for normalization

    # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
    # Both long and short terms now use DECAYLINEAR for consistent smoothing. (decay_linear_application)
    # Using tunable decay windows for both long and short terms. (window_length_tuning)
    long_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_LONG_DECAY)  # Decayed average illiquidity over a longer period
    short_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_SHORT_DECAY)  # Decayed average illiquidity over a shorter period

    # The illiquidity momentum factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative).
    # A positive value suggests illiquidity has increased over the long term relative to the short term.
    # This mechanism captures illiquidity trends, aiming for better predictive power.
    illiq_mom_factor = long_term_illiq_mean - short_term_illiq_mean

    # ==================================================================================================================
    # Volume Turnover Surge Factor Calculation
    # ==================================================================================================================

    # Tunable EMA windows for volume turnover surge. Addressing 'new_mechanism' and 'decay_function_choice' insights.
    VOL_SURGE_SHORT_EMA = optuna_helper.suggest_int("vol_surge_short_ema", 5, 20) # Short EMA window for turnover surge
    VOL_SURGE_LONG_EMA = optuna_helper.suggest_int("vol_surge_long_ema", 30, 90)   # Long EMA window for turnover surge

    # Calculate short and long term EMA of turnover.
    # Using EMA as an alternative decay function to DECAYLINEAR, as per 'decay_function_choice' insight.
    short_ema_turnover = EMA(turnover, VOL_SURGE_SHORT_EMA)
    long_ema_turnover = EMA(turnover, VOL_SURGE_LONG_EMA)

    # The volume turnover surge factor is the difference, indicating if recent turnover is higher than long-term average.
    # Positive values suggest increasing trading activity, which can precede price movements.
    vol_surge_factor = short_ema_turnover - long_ema_turnover

    # ==================================================================================================================
    # Combined Factor and Normalization
    # ==================================================================================================================

    # Combine the two factors. First, standardize each factor using ZSCORE to ensure proportional contribution.
    # Then sum them up. This addresses the 'normalization_strategy' insight by combining ZSCORE with summation.
    combined_factor = ZSCORE(illiq_mom_factor) + ZSCORE(vol_surge_factor)

    # Finally, rank the combined factor cross-sectionally. Higher rank implies stronger combined signal.
    return RANK(combined_factor)