from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, DECAYLINEAR, DELTA, ZSCORE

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

class Factor:
    def __init__(self):
        # Tunable window lengths for illiquidity momentum (from Parent 2, now tunable like Parent 1)
        # Narrowing these ranges based on 'parameter_range_tuning' insight to focus optimization.
        self.ILLIQ_MOM_LONG_DECAY = optuna_helper.suggest_int("illiq_mom_long_decay", 140, 180) # Tunable long decay window for illiquidity momentum, narrowed range
        self.ILLIQ_MOM_SHORT_DECAY = optuna_helper.suggest_int("illiq_mom_short_decay", 25, 50) # Tunable short decay window for illiquidity momentum, narrowed range
        self.ILLIQ_MOMENTUM_WEIGHT = optuna_helper.suggest_float("illiq_momentum_weight", 0.4, 0.7) # Tunable weight for illiquidity momentum component
        self.ILLIQ_MOM_POWER = optuna_helper.suggest_float("illiq_mom_power", 1.2, 1.6) # Tunable parameter for power transformation of illiquidity momentum, narrowed range
        self.ILLIQ_MOM_THRESHOLD = optuna_helper.suggest_float("illiq_mom_threshold", -0.1, 0.1) # Tunable parameter for thresholding illiquidity momentum

        # Tunable parameters for macro factors (from Parent 1)
        self.USDRUB_TREND_WINDOW = optuna_helper.suggest_int("usdrub_trend_window", 20, 40) # Tunable window for USDRUB trend
        self.USDRUB_LAG = optuna_helper.suggest_int("usdrub_lag", 3, 10) # Tunable lag for USDRUB returns
        # Adjusted default weight for USDRUB trend based on 'component_weight_optimization' insight.
        self.USDRUB_WEIGHT = optuna_helper.suggest_float("usdrub_weight", 0.2, 0.6) # Tunable weight for USDRUB trend, adjusted range

        self.BRENT_TREND_WINDOW = optuna_helper.suggest_int("brent_trend_window", 20, 40) # Tunable window for Brent oil trend
        self.BRENT_LAG = optuna_helper.suggest_int("brent_lag", 3, 7) # Tunable lag for Brent oil returns
        # Adjusted default weight for Brent trend based on 'component_weight_optimization' insight.
        self.BRENT_WEIGHT = optuna_helper.suggest_float("brent_weight", 0.1, 0.4) # Tunable weight for Brent trend, adjusted range

        self.RUONIA_TREND_WINDOW = optuna_helper.suggest_int("ruonia_trend_window", 20, 40) # Tunable window for RUONIA trend
        self.RUONIA_LAG = optuna_helper.suggest_int("ruonia_lag", 1, 5) # Tunable lag for RUONIA returns
        self.RUONIA_WEIGHT = optuna_helper.suggest_float("ruonia_weight", 0.05, 0.25) # Tunable weight for RUONIA trend, adjusted range

        # Tunable parameters for volume surge (from Parent 1)
        self.VOL_SURGE_SHORT_WINDOW = optuna_helper.suggest_int("vol_surge_short_window", 10, 30) # Tunable short window for volume surge
        self.VOL_SURGE_LONG_WINDOW = optuna_helper.suggest_int("vol_surge_long_window", 40, 80) # Tunable long window for volume surge
        self.VOL_SURGE_WEIGHT = optuna_helper.suggest_float("vol_surge_weight", 0.05, 0.25) # Tunable weight for volume surge, adjusted range
        self.VOL_SURGE_RESIDUAL_WEIGHT = optuna_helper.suggest_float("vol_surge_residual_weight", 0.1, 0.4) # Tunable weight for residual volume surge component
        self.VOL_SURGE_POWER = optuna_helper.suggest_float("vol_surge_power", 1.0, 1.5) # Tunable parameter for power transformation of volume surge

        # New parameter for macro interaction weight (from Parent 1)
        self.MACRO_INTERACTION_WEIGHT = optuna_helper.suggest_float("macro_interaction_weight", 0.1, 0.5) # Tunable weight for the interaction between USDRUB and Brent

        # New tunable constant for illiquidity scaling (from Parent 2, now with a slightly tighter range for better optimization)
        self.ILLIQ_SCALE_CONSTANT = optuna_helper.suggest_float("illiq_scale_constant", 0.8, 2.5) # Tunable exponent for illiquidity scaling to control non-linear amplification

        # New tunable parameters for Brent-to-USDRUB ratio trend
        self.BRENT_USDRUB_WINDOW = optuna_helper.suggest_int("brent_usdrub_window", 10, 30) # Tunable window for Brent/USDRUB ratio trend
        self.BRENT_USDRUB_WEIGHT = optuna_helper.suggest_float("brent_usdrub_weight", 0.08, 0.25) # Tunable weight for Brent/USDRUB ratio trend, adjusted range

    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        ret = panel["ret"].unstack("secid") # daily returns
        value = panel["value"].unstack("secid") # daily ruble turnover
        usdrub = panel["usdrub"].unstack("secid") # USDRUB exchange rate
        brent = panel["brent"].unstack("secid") # Brent oil price index
        ruonia = panel["ruonia"].unstack("secid") # RUONIA rate

        # Calculate Amihud illiquidity: |return| per ruble of volume (using 'value' as denominator, addressing operator_choice)
        # Handle division by zero by using .where(value > 0) to avoid infinite values.
        illiq_unscaled = ret.abs() / value.where(value > 0) # |return| per ruble turnover

        # Dynamically scale illiquidity by the inverse of its interquartile range (IQR) (from Parent 2)
        # This makes the illiquidity metric more comparable across different periods and securities.
        # This addresses the 'scaling_factor_robustness' insight.
        iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
        # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is.
        iqr = iqr.where(iqr != 0, 1e-6)
        # Scale illiquidity by 1/IQR for normalization, then raise to a tunable power to amplify non-linear effects.
        illiq = (illiq_unscaled * (1 / iqr))**self.ILLIQ_SCALE_CONSTANT # Tunable constant applied here

        # Calculate illiquidity momentum: long-term average illiquidity minus short-term average. (from Parent 2)
        # Using tunable decay windows for both long and short terms, defined in __init__.
        # DECAYLINEAR is used for both long and short averages for consistency and smoother weighting.
        # This aligns with the 'decay_linear_application' insight.
        long_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_LONG_DECAY) # Decayed long-term illiquidity mean
        short_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_SHORT_DECAY) # Decayed short-term illiquidity mean

        # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
        # Simplified power transformation to improve robustness and readability, addressing 'power_transformation_thresholding' insight.
        illiq_mom = long_term_illiq_mean - short_term_illiq_mean
        # Apply absolute value, clip, power, and then reapply the original sign for robust transformation.
        illiq_mom = np.sign(illiq_mom) * (illiq_mom.abs().clip(lower=self.ILLIQ_MOM_THRESHOLD))**self.ILLIQ_MOM_POWER

        # Calculate USDRUB daily returns for macro conditioning, using a lag defined in __init__. (from Parent 1)
        usdrub_returns = DELTA(usdrub, self.USDRUB_LAG) / usdrub.shift(self.USDRUB_LAG)
        # Calculate a decay-weighted trend for USDRUB with a tunable window defined in __init__.
        usdrub_trend = DECAYLINEAR(usdrub_returns, self.USDRUB_TREND_WINDOW)
        # Reverting NaN handling for macro trends to fillna(0) based on lineage insights for better performance.
        usdrub_trend = usdrub_trend.ffill().fillna(0)

        # Calculate Brent oil daily returns for macro conditioning, using a lag defined in __init__. (from Parent 1)
        brent_returns = DELTA(brent, self.BRENT_LAG) / brent.shift(self.BRENT_LAG)
        # Calculate a decay-weighted trend for Brent with a tunable window defined in __init__.
        brent_trend = DECAYLINEAR(brent_returns, self.BRENT_TREND_WINDOW)
        # Reverting NaN handling for macro trends to fillna(0) based on lineage insights for better performance.
        brent_trend = brent_trend.ffill().fillna(0)

        # Calculate RUONIA daily returns for macro conditioning, using a lag defined in __init__. (from Parent 1)
        ruonia_returns = DELTA(ruonia, self.RUONIA_LAG) / ruonia.shift(self.RUONIA_LAG)
        # Calculate a decay-weighted trend for RUONIA with a tunable window defined in __init__.
        ruonia_trend = DECAYLINEAR(ruonia_returns, self.RUONIA_TREND_WINDOW)
        # Reverting NaN handling for macro trends to fillna(0) based on lineage insights for better performance.
        ruonia_trend = ruonia_trend.ffill().fillna(0)

        # Calculate volume surge: short-term decaying average volume over long-term decaying average volume. (from Parent 1)
        # Tunable windows defined in __init__.
        short_term_volume = DECAYLINEAR(value, self.VOL_SURGE_SHORT_WINDOW)
        long_term_volume = DECAYLINEAR(value, self.VOL_SURGE_LONG_WINDOW)
        volume_surge_ratio = short_term_volume / long_term_volume.where(long_term_volume != 0, 1e-6)
        # Apply robust power transformation to volume surge ratio for consistency.
        volume_surge_ratio = np.sign(volume_surge_ratio) * (volume_surge_ratio.abs().clip(lower=1e-6))**self.VOL_SURGE_POWER
        # Calculate residual volume surge by subtracting a weighted decaying linear average from the current surge.
        volume_surge_residual = volume_surge_ratio - self.VOL_SURGE_RESIDUAL_WEIGHT * DECAYLINEAR(volume_surge_ratio, self.VOL_SURGE_SHORT_WINDOW)

        # Retaining NaN handling for volume surge ratio as ffill().fillna(0), confirmed stable by lineage.
        volume_surge_ratio = volume_surge_ratio.ffill().fillna(0)
        volume_surge_residual = volume_surge_residual.ffill().fillna(0)

        # Calculate interaction term between USDRUB and Brent trends. (from Parent 1)
        macro_interaction_term = ZSCORE(usdrub_trend) * ZSCORE(brent_trend)

        # Calculate Brent to USDRUB ratio trend - new macro factor
        # Robust division by handling potential zero values in usdrub, per 'robustness_enhancement' insight.
        brent_to_usdrub_ratio = brent / usdrub.where(usdrub != 0, 1e-6)
        brent_to_usdrub_ratio_trend = DECAYLINEAR(brent_to_usdrub_ratio, self.BRENT_USDRUB_WINDOW)
        brent_to_usdrub_ratio_trend = brent_to_usdrub_ratio_trend.ffill().fillna(0)

        # Combine illiquidity momentum, USDRUB trend, Brent trend, RUONIA trend, volume surge, and macro interaction using tunable weights.
        # All components are Z-scored to ensure they contribute proportionally.
        # Tunable weights for all components address the 'component_interaction_modeling' and 'weight_optimization' insights.
        combined_factor = self.ILLIQ_MOMENTUM_WEIGHT * ZSCORE(illiq_mom) + \
                          self.USDRUB_WEIGHT * ZSCORE(usdrub_trend) + \
                          self.VOL_SURGE_WEIGHT * ZSCORE(volume_surge_ratio) + \
                          self.VOL_SURGE_RESIDUAL_WEIGHT * ZSCORE(volume_surge_residual) + \
                          self.BRENT_WEIGHT * ZSCORE(brent_trend) + \
                          self.RUONIA_WEIGHT * ZSCORE(ruonia_trend) + \
                          self.MACRO_INTERACTION_WEIGHT * macro_interaction_term + \
                          self.BRENT_USDRUB_WEIGHT * ZSCORE(brent_to_usdrub_ratio_trend)

        # Rank the combined factor cross-sectionally.
        return RANK(combined_factor)

# The entrypoint function to instantiate the Factor class and call its entrypoint method
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)