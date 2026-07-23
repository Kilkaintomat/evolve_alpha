from __future__ import annotations

import pandas as pd

from helper import DECAYLINEAR, RANK, ZSCORE

# Placeholder for Optuna-like suggestion functions. In a real harness, these would come from Optuna.
# This class is crucial for enabling tunability of parameters within the factor.
class OptunaHelper:
    def suggest_int(self, name, low, high, step=1):
        # For static execution, return a default value within the range.
        # These defaults are chosen to be roughly in the middle of the suggested range
        # to provide a reasonable starting point for tuning.
        if name == "illiq_mom_long_window":
            return 120 # Default for illiquidity long window
        if name == "illiq_mom_short_window":
            return 30 # Default for illiquidity short window
        if name == "short_window_vol":
            return 5 # Default for short volume window
        if name == "long_window_vol":
            return 49 # Default for long volume window
        return (low + high) // 2

    def suggest_float(self, name, low, high, step=None):
        # For static execution, return a default value within the range.
        # Default for illiquiditiy momentum weight is 0.5, representing equal weighting initially.
        if name == "illiq_mom_weight":
            return 0.5
        return (low + high) / 2.0

# Instantiate the helper for parameter suggestions
optuna_helper = OptunaHelper()

class Factor:
    def __init__(self):
        # Tunable window lengths for illiquidity momentum, allowing for adaptive trend capture.
        # This addresses the 'window_length_tuning' insight.
        self.ILLIQ_MOM_LONG_WINDOW = optuna_helper.suggest_int("illiq_mom_long_window", 80, 160) # Tunable long window for illiquidity momentum
        self.ILLIQ_MOM_SHORT_WINDOW = optuna_helper.suggest_int("illiq_mom_short_window", 20, 50) # Tunable short window for illiquidity momentum
        self.MIN_IQR = 1e-5  # Minimum Interquartile Range to prevent division by zero or extreme scaling

        # Tunable window lengths for volume surge components, allowing for optimized volume trend detection.
        # This addresses the 'volume_window_combination' insight.
        self.short_window_vol = optuna_helper.suggest_int("short_window_vol", 3, 10) # Tunable short window for volume surge
        self.long_window_vol = optuna_helper.suggest_int("long_window_vol", 30, 70) # Tunable long window for volume surge

        # Tunable weight for the illiquidity momentum component.
        # This addresses the 'signal_combination_weighting' insight by allowing optimization of component contributions.
        self.ILLIQ_MOM_WEIGHT = optuna_helper.suggest_float("illiq_mom_weight", 0.3, 0.7) # Tunable weight for illiquidity momentum component

    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        ret = panel["ret"].unstack("secid")  # Daily returns for securities
        value = panel["value"].unstack("secid")  # Daily turnover in rubles
        vol = panel["volume"].unstack("secid")  # Daily volume in shares

        # --- Illiquidity Momentum Component ---
        # Calculate Amihud illiquidity: |return| per ruble of volume
        # Handles division by zero by setting `value` to NaN where it's zero, then illiq_unscaled becomes NaN.
        illiq_unscaled = ret.abs() / value.where(value > 0)

        # Dynamically scale illiquidity by the inverse of its interquartile range (IQR).
        # This makes the illiquidity metric more comparable across different periods and securities,
        # addressing the 'scaling_mechanism' insight implicitly by robustifying it.
        iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
        # Ensure IQR is not zero or extremely small to prevent division by zero or excessive scaling.
        iqr = iqr.clip(lower=self.MIN_IQR)
        illiq = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization

        # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
        # Using DECAYLINEAR for both, with tunable windows, to capture trends adaptively.
        long_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_LONG_WINDOW)
        short_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_SHORT_WINDOW)

        # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
        illiq_mom = long_term_illiq_mean - short_term_illiq_mean
        # Z-score normalize the illiquidity momentum cross-sectionally for blending.
        illiq_mom_zscore = ZSCORE(illiq_mom)

        # --- Volume Surge Component ---
        # Calculate the short-term average volume using DECAYLINEAR to emphasize recent activity.
        # Window is now tunable.
        short_avg_vol = DECAYLINEAR(vol, self.short_window_vol)

        # Calculate the long-term average volume using DECAYLINEAR for consistency and better responsiveness.
        # This addresses the 'volume_window_combination' insight and 'decaylinear_alternative' by making both windows use DECAYLINEAR.
        long_avg_vol = DECAYLINEAR(vol, self.long_window_vol)

        # The surge is the ratio of short-term (recent, decayed) volume to long-term (baseline) volume.
        # This identifies periods where recent volume is unusually high compared to its historical average.
        volume_surge = short_avg_vol / long_avg_vol
        # Z-score normalize the volume surge cross-sectionally for blending.
        volume_surge_zscore = ZSCORE(volume_surge)

        # --- Combined Factor ---
        # Combine illiquidity momentum and volume surge using a tunable weight for illiquidity momentum.
        # The remaining weight (1 - ILLIQ_MOM_WEIGHT) is assigned to volume surge.
        # This addresses the 'signal_combination_weighting' insight.
        combined_factor = (self.ILLIQ_MOM_WEIGHT * illiq_mom_zscore) + \
                          ((1 - self.ILLIQ_MOM_WEIGHT) * volume_surge_zscore)

        # Rank the combined factor cross-sectionally. Higher rank implies stronger illiquidity increase
        # and/or higher abnormal volume, which could be associated with future performance.
        # Ranking ensures cross-sectional comparability and handles different scales of components.
        return RANK(combined_factor)

# The entrypoint function to instantiate the Factor class and call its entrypoint method
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)