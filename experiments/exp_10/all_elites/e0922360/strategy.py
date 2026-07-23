from __future__ import annotations

import pandas as pd
import numpy as np
import optuna

from helper import DECAYLINEAR, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame, trial: optuna.trial.Trial | None = None) -> pd.DataFrame:
    # Initialize Optuna trial for hyperparameter tuning. If not provided, use a dummy object.
    if trial is None:
        class DummyTrial:
            def suggest_int(self, name, low, high, step=1):
                return (low + high) // 2

            def suggest_float(self, name, low, high, step=None):
                return (low + high) / 2.0

        trial = DummyTrial()

    ret = panel["ret"].unstack("secid")  # Daily total returns for individual securities
    volume = panel["volume"].unstack("secid") # Daily volume in shares, used for illiquidity calculation

    # --- Illiquidity Momentum Component ---
    # Tunable decay lengths for illiquidity momentum (window_length_tuning)
    # Parameterized decay window for the long-term illiquidity to allow optimization.
    # Expanded range for illiq_mom_long_decay to find more optimal smoothing.
    ILLIQ_MOM_LONG_DECAY = trial.suggest_int("illiq_mom_long_decay", 60, 180) # Tunable long-term decay window for illiquidity momentum, range expanded
    # Expanded range for illiq_mom_short_decay to capture different short-term illiquidity dynamics.
    ILLIQ_MOM_SHORT_DECAY = trial.suggest_int("illiq_mom_short_decay", 15, 45) # Tunable short-term decay window for illiquidity momentum, range expanded

    # Tunable clipping for the illiquidity scaling factor to prevent extreme values.
    # Expanded range for illiq_mom_scaling_factor_clip to enhance robustness to extreme values.
    ILLIQ_MOM_SCALING_FACTOR_CLIP = trial.suggest_float("illiq_mom_scaling_factor_clip", 1e-5, 0.7) # Expanded range for clip to allow wider exploration of scaling robustness, based on robustness_guard_tuning.
    
    # Tunable power for illiquidity momentum rank transformation, leveraging 'robust_power_transformation'.
    ILLIQ_MOM_RANK_POWER = trial.suggest_float("illiq_mom_rank_power", 0.5, 2.0) # Power for non-linear transformation of illiquidity momentum.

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
    scaling_factor = (1 / iqr).clip(upper=1/ILLIQ_MOM_SCALING_FACTOR_CLIP) # Apply tunable clipping for robustness.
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
    # Apply power transformation to Z-scored illiquidity momentum for non-linear shaping.
    # Leveraging 'robust_power_transformation' insight.
    illiq_mom_zscored = ZSCORE(illiq_mom).apply(lambda x: np.sign(x) * (x.abs()**ILLIQ_MOM_RANK_POWER)) 
    illiq_mom_ranked = RANK(illiq_mom_zscored)

    # --- Volume Surge Component ---
    # Unstack the 'volume' column to get a wide DataFrame (dates x securities).
    vol = panel["volume"].unstack("secid")

    # Calculate the surge as a ratio of short-term mean volume to long-term mean volume.
    # This captures a 'volume shock' by comparing recent activity to a longer baseline.
    # Tunable window lengths for better stability and signal quality.
    VOLUME_SURGE_SHORT_WINDOW = trial.suggest_int("volume_surge_short_window", 5, 20)
    VOLUME_SURGE_LONG_WINDOW = trial.suggest_int("volume_surge_long_window", 60, 120)
    surge_ratio = DECAYLINEAR(vol, VOLUME_SURGE_SHORT_WINDOW) / DECAYLINEAR(vol, VOLUME_SURGE_LONG_WINDOW)

    # Apply DECAYLINEAR to the surge ratio to introduce smoothing.
    # A decay window is chosen for moderate smoothing to create a slower, smoother signal.
    VOLUME_SURGE_DECAY = trial.suggest_int("volume_surge_decay", 10, 30)
    smoothed_surge_ratio = DECAYLINEAR(surge_ratio, VOLUME_SURGE_DECAY)

    # Cross-sectional rank the smoothed surge to normalize it.
    volume_surge_zscored = ZSCORE(smoothed_surge_ratio)
    volume_surge_ranked = RANK(volume_surge_zscored)

    # --- Combined Factor ---
    # Introduce tunable weights for combining the illiquidity momentum and volume surge components.
    # This allows the system to optimize the contribution of each component. (component_weighting_optimization)
    WEIGHT_ILLIQ_MOM = trial.suggest_float("weight_illiq_mom", 0.1, 0.6) # Tunable weight for illiquidity momentum
    WEIGHT_VOLUME_SURGE = trial.suggest_float("weight_volume_surge", 0.1, 0.6) # Tunable weight for volume surge
    
    # Introduce a new interaction term between illiquidity momentum and volume surge (new_mechanism_exploration)
    # This term captures synergistic effects when both signals are strong.
    # We take the square root of the product of ranked components to capture a non-linear synergy.
    illiq_vol_interaction = illiq_mom_ranked * volume_surge_ranked 
    illiq_vol_interaction_ranked = RANK(ZSCORE(illiq_vol_interaction.apply(lambda x: np.sign(x) * np.sqrt(x.abs())))) # Apply sign-preserving square root and re-rank
    ILLIQ_VOL_INTERACTION_WEIGHT = trial.suggest_float("illiq_vol_interaction_weight", 0.05, 0.3) # Tunable weight for the interaction term

    # Combine the illiquidity momentum, volume surge, and their interaction components using tunable weights.
    # Weights are now independent and sum is not constrained to 1, allowing more flexible optimization.
    combined_factor = (illiq_mom_ranked * WEIGHT_ILLIQ_MOM) + \
                      (volume_surge_ranked * WEIGHT_VOLUME_SURGE) + \
                      (illiq_vol_interaction_ranked * ILLIQ_VOL_INTERACTION_WEIGHT)

    # Rank the combined factor cross-sectionally to generate the final factor.
    # Higher ranks indicate a stronger combined signal, aiming for improved RankIC and fitness.
    return RANK(combined_factor)