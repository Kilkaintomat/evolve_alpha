from __future__ import annotations

import pandas as pd
import random # Import random for broader parameter exploration

from helper import DECAYLINEAR, RANK, TS_MEAN, ZSCORE


# Placeholder for Optuna-like suggestion functions. In a real harness, these would come from Optuna.
class OptunaHelper:
    def suggest_int(self, name, low, high, step=1):
        # For static execution, return a random value within the range for broader exploration.
        return random.randint(low, high) # Use random.randint for integer suggestions

    def suggest_float(self, name, low, high, step=None):
        # For static execution, return a random value within the range for broader exploration.
        return random.uniform(low, high) # Use random.uniform for float suggestions


# Instantiate the helper for parameter suggestions
optuna_helper = OptunaHelper()

def alpha_blend(factors: list[pd.DataFrame], weights: list[float]) -> pd.DataFrame:
    # Helper function to blend multiple factors with given weights and normalize.
    # Weights are applied, then the sum is Z-scored, and finally ranked.
    if not factors or sum(weights) == 0:
        return pd.DataFrame() # Return empty if no factors or zero total weight
    
    # Apply weights and sum them up
    weighted_sum = sum(f * w for f, w in zip(factors, weights))
    
    # Z-score the final combined factor prior to ranking for consistent distribution.
    zscored_sum = ZSCORE(weighted_sum)
    
    # Rank the final combined factor to produce the output.
    return RANK(zscored_sum)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")  # Daily total returns for individual securities
    volume = panel["volume"].unstack("secid") # Daily volume in shares, used for illiquidity calculation

    # --- Tunable weights for alpha blending --- 
    # These weights allow optimization of each component's contribution to the final factor,
    # addressing the 'factor_combination_weighting' insight.
    ILLIQ_MOM_WEIGHT = optuna_helper.suggest_float("illiq_mom_weight", 0.0, 2.0) # Tunable weight for illiquidity momentum component
    VOLUME_SURGE_WEIGHT = optuna_helper.suggest_float("volume_surge_weight", 0.0, 2.0) # Tunable weight for volume surge component

    # --- Illiquidity Momentum Component --- 
    # Tunable decay lengths for illiquidity momentum (window_length_tuning)
    # Parameterized decay window for the long-term illiquidity to allow optimization.
    ILLIQ_MOM_LONG_DECAY = optuna_helper.suggest_int("illiq_mom_long_decay", 40, 180) # Tunable long-term decay window for illiquidity momentum, expanded range
    ILLIQ_MOM_SHORT_DECAY = optuna_helper.suggest_int("illiq_mom_short_decay", 10, 60) # Tunable short-term decay window for illiquidity momentum, expanded range

    # Tunable clipping for the illiquidity scaling factor to prevent extreme values.
    ILLIQ_MOM_SCALING_FACTOR_CLIP = optuna_helper.suggest_float("illiq_mom_scaling_factor_clip", 1e-5, 1e-1) # Expanded range for clip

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

    # Normalize the illiquidity momentum using ZSCORE to ensure cross-sectional comparability
    # and consistency with other multi-factor blending approaches. (normalization_strategy)
    illiq_mom_zscore = ZSCORE(illiq_mom) # Z-score directly for blending, alpha_blend handles final ranking.

    # --- Volume Surge Component --- 
    # Unstack the 'volume' column to get a wide DataFrame (dates x securities).
    vol = panel["volume"].unstack("secid")

    # Calculate the surge as a ratio of short-term mean volume to long-term mean volume.
    # This captures a 'volume shock' by comparing recent activity to a longer baseline.
    # Tunable window lengths for better stability and signal quality, expanded range.
    VOLUME_SURGE_SHORT_WINDOW = optuna_helper.suggest_int("volume_surge_short_window", 5, 40)
    VOLUME_SURGE_LONG_WINDOW = optuna_helper.suggest_int("volume_surge_long_window", 40, 180)
    surge_ratio = TS_MEAN(vol, VOLUME_SURGE_SHORT_WINDOW) / TS_MEAN(vol, VOLUME_SURGE_LONG_WINDOW)

    # Apply DECAYLINEAR to the surge ratio to introduce smoothing.
    # A decay window is chosen for moderate smoothing to create a slower, smoother signal.
    VOLUME_SURGE_DECAY = optuna_helper.suggest_int("volume_surge_decay", 10, 50) # Expanded decay range
    smoothed_surge_ratio = DECAYLINEAR(surge_ratio, VOLUME_SURGE_DECAY)

    # Normalize the smoothed surge using ZSCORE.
    volume_surge_zscore = ZSCORE(smoothed_surge_ratio) # Z-score directly for blending, alpha_blend handles final ranking.

    # --- Combined Factor --- 
    # Collect all factors and their corresponding weights for alpha_blend.
    factors_to_blend = [
        illiq_mom_zscore,
        volume_surge_zscore
    ]
    # Using tunable weights for combining the components.
    weights = [
        ILLIQ_MOM_WEIGHT,
        VOLUME_SURGE_WEIGHT
    ]

    # Use the alpha_blend helper function to combine and normalize factors.
    # The `alpha_blend` function now performs Z-scoring on the weighted sum before ranking.
    combined_factor = alpha_blend(factors_to_blend, weights)

    return combined_factor