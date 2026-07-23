from __future__ import annotations

import pandas as pd

from helper import DECAYLINEAR, RANK, TS_MEAN, ZSCORE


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
    ret = panel["ret"].unstack("secid")  # Daily total returns for individual securities
    volume = panel["volume"].unstack("secid") # Daily volume in shares, used for illiquidity calculation

    # --- Illiquidity Momentum Component ---
    # Tunable decay lengths for illiquidity momentum (window_length_tuning)
    # Parameterized decay window for the long-term illiquidity to allow optimization.
    ILLIQ_MOM_LONG_DECAY = optuna_helper.suggest_int("illiq_mom_long_decay", 60, 120) # Tunable long-term decay window for illiquidity momentum, slightly shortened for responsiveness
    ILLIQ_MOM_SHORT_DECAY = optuna_helper.suggest_int("illiq_mom_short_decay", 15, 30) # Tunable short-term decay window for illiquidity momentum, slightly shortened for responsiveness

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

    # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative).
    # A positive value suggests illiquidity has increased over the long term relative to the short term.
    # This mechanism captures illiquidity trends, aiming for better predictive power. (factor_interpretation)
    illiq_mom = long_term_illiq_mean - short_term_illiq_mean

    # Normalize the illiquidity momentum using ZSCORE before ranking to ensure cross-sectional comparability
    # and consistency with other multi-factor blending approaches. (normalization_strategy)
    illiq_mom_ranked = RANK(ZSCORE(illiq_mom))

    # --- Volume Surge Component ---
    # Unstack the 'volume' column to get a wide DataFrame (dates x securities).
    vol = panel["volume"].unstack("secid")

    # Calculate the surge as a ratio of short-term mean volume to long-term mean volume.
    # This captures a 'volume shock' by comparing recent activity to a longer baseline.
    # Tunable window lengths for better stability and signal quality.
    VOLUME_SURGE_SHORT_WINDOW = optuna_helper.suggest_int("volume_surge_short_window", 5, 20)
    VOLUME_SURGE_LONG_WINDOW = optuna_helper.suggest_int("volume_surge_long_window", 60, 120)
    surge_ratio = TS_MEAN(vol, VOLUME_SURGE_SHORT_WINDOW) / TS_MEAN(vol, VOLUME_SURGE_LONG_WINDOW)

    # Apply DECAYLINEAR to the surge ratio to introduce smoothing.
    # A decay window is chosen for moderate smoothing to create a slower, smoother signal.
    VOLUME_SURGE_DECAY = optuna_helper.suggest_int("volume_surge_decay", 10, 30)
    smoothed_surge_ratio = DECAYLINEAR(surge_ratio, VOLUME_SURGE_DECAY)

    # Cross-sectional rank the smoothed surge to normalize it.
    volume_surge_ranked = RANK(smoothed_surge_ratio)

    # --- Combined Factor ---
    # Combine the illiquidity momentum and volume surge components.
    # Equal weighting is used initially to blend these two distinct alpha sources, aiming for improved robustness.
    combined_factor = illiq_mom_ranked + volume_surge_ranked

    # Rank the combined factor cross-sectionally to generate the final factor.
    # Higher ranks indicate a stronger combined signal, aiming for improved RankIC and fitness.
    return RANK(combined_factor)