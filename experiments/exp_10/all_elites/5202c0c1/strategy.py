from __future__ import annotations

import pandas as pd
import optuna
import numpy as np

from helper import DECAYLINEAR, RANK, TS_MEAN, ZSCORE, CORR # Import CORR for price-volume correlation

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
    # Tunable decay lengths for illiquidity momentum (window_length_tuning).
    # Narrowed ranges based on 'hyperparameter_range_optimization' to focus search.
    ILLIQ_MOM_LONG_DECAY = trial.suggest_int("illiq_mom_long_decay", 90, 180) # Tunable long-term decay window for illiquidity momentum, narrowed range.
    ILLIQ_MOM_SHORT_DECAY = trial.suggest_int("illiq_mom_short_decay", 15, 50) # Tunable short-term decay window for illiquidity momentum, narrowed range.

    # Tunable clipping for the illiquidity scaling factor to prevent extreme values.
    # Adjusted range based on 'scaling_factor_robustness' for better stability.
    ILLIQ_MOM_SCALING_FACTOR_CLIP = trial.suggest_float("illiq_mom_scaling_factor_clip", 1e-5, 5e-1) # Adjusted clip range for robustness.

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
    illiq_mom_ranked = ZSCORE(illiq_mom)

    # --- Volume Surge Component ---
    # Unstack the 'volume' column to get a wide DataFrame (dates x securities).
    vol = panel["volume"].unstack("secid")

    # Calculate the surge as a ratio of short-term mean volume to long-term mean volume.
    # This captures a 'volume shock' by comparing recent activity to a longer baseline.
    # Tunable window lengths for better stability and signal quality.
    VOLUME_SURGE_SHORT_WINDOW = trial.suggest_int("volume_surge_short_window", 10, 40) # Narrowed range for volume surge short window.
    VOLUME_SURGE_LONG_WINDOW = trial.suggest_int("volume_surge_long_window", 50, 180) # Narrowed range for volume surge long window.
    surge_ratio = TS_MEAN(vol, VOLUME_SURGE_SHORT_WINDOW) / TS_MEAN(vol, VOLUME_SURGE_LONG_WINDOW).where(TS_MEAN(vol, VOLUME_SURGE_LONG_WINDOW) != 0, 1e-6)

    # Apply DECAYLINEAR to the surge ratio to introduce smoothing.
    # A decay window is chosen for moderate smoothing to create a slower, smoother signal.
    VOLUME_SURGE_DECAY = trial.suggest_int("volume_surge_decay", 10, 50) # Narrowed range for volume surge decay.
    smoothed_surge_ratio = DECAYLINEAR(surge_ratio, VOLUME_SURGE_DECAY)

    # Cross-sectional rank the smoothed surge to normalize it.
    volume_surge_ranked = ZSCORE(smoothed_surge_ratio)

    # --- Price-Volume Correlation Component ---
    # Calculate the correlation between daily returns and daily volume over a tunable window.
    PV_CORR_WINDOW = trial.suggest_int("pv_corr_window", 30, 120) # Narrowed range for price-volume correlation window.
    pv_corr = CORR(ret, vol, PV_CORR_WINDOW)
    
    # Apply DECAYLINEAR to smooth the price-volume correlation signal.
    PV_CORR_DECAY = trial.suggest_int("pv_corr_decay", 15, 70) # Narrowed range for smoothing correlation decay.
    smoothed_pv_corr = DECAYLINEAR(pv_corr, PV_CORR_DECAY)
    
    # Cross-sectional rank the smoothed price-volume correlation.
    pv_corr_ranked = ZSCORE(smoothed_pv_corr)

    # --- Combined Factor ---
    # Introduce tunable weights for combining the components.
    # This allows the system to optimize the contribution of each component.
    WEIGHT_ILLIQ_MOM = trial.suggest_float("weight_illiq_mom", 0.1, 0.6) # Tunable weight for illiquidity momentum
    WEIGHT_VOLUME_SURGE = trial.suggest_float("weight_volume_surge", 0.1, 0.6) # Tunable weight for volume surge
    WEIGHT_PV_CORR = trial.suggest_float("weight_pv_corr", 0.05, 0.4) # Tunable weight for price-volume correlation
    WEIGHT_ILLIQ_VOL_INTERACTION = trial.suggest_float("weight_illiq_vol_interaction", 0.0, 0.3) # Tunable weight for illiquidity-volume interaction term.

    # Create an interaction term between illiquidity momentum and volume surge (factor_interaction_search)
    # Normalizing both components before multiplication to prevent dominance by one.
    illiq_vol_interaction = illiq_mom_ranked * volume_surge_ranked

    # Normalize weights to sum to 1.0 to ensure a fair combination.
    total_weight = WEIGHT_ILLIQ_MOM + WEIGHT_VOLUME_SURGE + WEIGHT_PV_CORR + WEIGHT_ILLIQ_VOL_INTERACTION
    
    combined_factor = (illiq_mom_ranked * (WEIGHT_ILLIQ_MOM / total_weight)) + \
                      (volume_surge_ranked * (WEIGHT_VOLUME_SURGE / total_weight)) + \
                      (pv_corr_ranked * (WEIGHT_PV_CORR / total_weight)) + \
                      (illiq_vol_interaction * (WEIGHT_ILLIQ_VOL_INTERACTION / total_weight))

    # Rank the combined factor cross-sectionally to generate the final factor.
    # Higher ranks indicate a stronger combined signal, aiming for improved RankIC and fitness.
    return RANK(combined_factor)