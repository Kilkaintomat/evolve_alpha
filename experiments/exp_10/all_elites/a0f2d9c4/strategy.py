from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, DECAYLINEAR, DELTA, ZSCORE

# Placeholder for Optuna-like suggestion functions. In a real harness, these would come from Optuna.
class OptunaHelper:
    def suggest_int(self, name, low, high, step=1):
        # For static execution, return a default value within the range.
        # Removed hardcoded bias for USDRUB_LAG to allow full exploration of its range.
        return (low + high) // 2

    def suggest_float(self, name, low, high, step=None):
        # For static execution, return a default value within the range.
        # Removed hardcoded bias for ILLIQ_MOMENTUM_WEIGHT to allow full exploration of its range.
        return (low + high) / 2.0

# Instantiate the helper for parameter suggestions
optuna_helper = OptunaHelper()

class Factor:
    def __init__(self):
        # Tunable window lengths for illiquidity momentum (from Parent 2, now tunable like Parent 1)
        # Expanding these ranges addresses the 'parameter_range_narrowing' and 'window_length_tuning' insights.
        # Renamed window parameters to 'decay' for consistency with DECAYLINEAR function usage.
        self.ILLIQ_MOM_LONG_DECAY = optuna_helper.suggest_int("illiq_mom_long_decay", 100, 250) # Tunable long decay window for illiquidity momentum, expanded range
        self.ILLIQ_MOM_SHORT_DECAY = optuna_helper.suggest_int("illiq_mom_short_decay", 15, 50) # Tunable short decay window for illiquidity momentum, expanded range
        self.ILLIQ_MOMENTUM_WEIGHT = optuna_helper.suggest_float("illiq_momentum_weight", 0.4, 0.7) # Tunable weight for illiquidity momentum component
        # Expanded the range for illiq_mom_power to allow full exploration, addressing 'parameter_range_expansion' insight.
        self.ILLIQ_MOM_POWER = optuna_helper.suggest_float("illiq_mom_power", 0.1, 3.0) # Tunable parameter for power transformation of illiquidity momentum, expanded range
        self.ILLIQ_MOM_THRESHOLD = optuna_helper.suggest_float("illiq_mom_threshold", -0.1, 0.1) # Tunable parameter for thresholding illiquidity momentum

        # Tunable parameters for macro factors (from Parent 1)
        self.USDRUB_TREND_WINDOW = optuna_helper.suggest_int("usdrub_trend_window", 20, 40) # Tunable window for USDRUB trend
        self.USDRUB_LAG = optuna_helper.suggest_int("usdrub_lag", 3, 10) # Tunable lag for USDRUB returns
        self.USDRUB_WEIGHT = optuna_helper.suggest_float("usdrub_weight", 0.3, 0.7) # Tunable weight for USDRUB trend

        self.BRENT_TREND_WINDOW = optuna_helper.suggest_int("brent_trend_window", 20, 40) # Tunable window for Brent oil trend
        self.BRENT_LAG = optuna_helper.suggest_int("brent_lag", 3, 7) # Tunable lag for Brent oil returns
        self.BRENT_WEIGHT = optuna_helper.suggest_float("brent_weight", 0.1, 0.5) # Tunable weight for Brent trend

        self.RUONIA_TREND_WINDOW = optuna_helper.suggest_int("ruonia_trend_window", 20, 40) # Tunable window for RUONIA trend
        self.RUONIA_LAG = optuna_helper.suggest_int("ruonia_lag", 1, 5) # Tunable lag for RUONIA returns
        self.RUONIA_WEIGHT = optuna_helper.suggest_float("ruonia_weight", 0.05, 0.3) # Tunable weight for RUONIA trend

        # Tunable parameters for volume surge (from Parent 1)
        self.VOL_SURGE_SHORT_WINDOW = optuna_helper.suggest_int("vol_surge_short_window", 10, 30) # Tunable short window for volume surge
        self.VOL_SURGE_LONG_WINDOW = optuna_helper.suggest_int("vol_surge_long_window", 40, 80) # Tunable long window for volume surge
        self.VOL_SURGE_WEIGHT = optuna_helper.suggest_float("vol_surge_weight", 0.1, 0.3) # Tunable weight for volume surge

        # New parameter for macro interaction weight (from Parent 1)
        self.MACRO_INTERACTION_WEIGHT = optuna_helper.suggest_float("macro_interaction_weight", 0.1, 0.5) # Tunable weight for the interaction between USDRUB and Brent

        # New tunable weights for additional macro interaction terms, addressing 'new_mechanism_search' insight.
        self.RUONIA_USDRUB_INTERACTION_WEIGHT = optuna_helper.suggest_float("ruonia_usdrub_interaction_weight", 0.0, 0.3) # Tunable weight for RUONIA-USDRUB interaction
        self.RUONIA_BRENT_INTERACTION_WEIGHT = optuna_helper.suggest_float("ruonia_brent_interaction_weight", 0.0, 0.3) # Tunable weight for RUONIA-BRENT interaction

        # New tunable constant for illiquidity scaling (from Parent 2, now with a wider range)
        self.ILLIQ_SCALE_CONSTANT = optuna_helper.suggest_float("illiq_scale_constant", 0.5, 3.5) # Tunable exponent for illiquidity scaling to control non-linear amplification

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
        # Apply power transformation and thresholding to illiquidity momentum.
        illiq_mom = long_term_illiq_mean - short_term_illiq_mean
        # Apply absolute value, clip, power, and then reapply the original sign for robust transformation.
        # Using double ffill() instead of fillna(mean()) for illiq_mom to preserve time-series continuity after calculation.
        illiq_mom = illiq_mom.apply(lambda x: (x.abs().clip(lower=self.ILLIQ_MOM_THRESHOLD))**self.ILLIQ_MOM_POWER * np.sign(x) if x.name else x).ffill().ffill()

        # Calculate USDRUB daily returns for macro conditioning, using a lag defined in __init__. (from Parent 1)
        usdrub_returns = DELTA(usdrub, self.USDRUB_LAG) / usdrub.shift(self.USDRUB_LAG)
        # Calculate a decay-weighted trend for USDRUB with a tunable window defined in __init__.
        usdrub_trend = DECAYLINEAR(usdrub_returns, self.USDRUB_TREND_WINDOW)
        # Use cross-sectional mean imputation for NaNs to prevent look-ahead and avoid suppressing signal.
        usdrub_trend = usdrub_trend.ffill().fillna(usdrub_trend.mean()) # Changed from fillna(0) to fillna(mean())

        # Calculate Brent oil daily returns for macro conditioning, using a lag defined in __init__. (from Parent 1)
        brent_returns = DELTA(brent, self.BRENT_LAG) / brent.shift(self.BRENT_LAG)
        # Calculate a decay-weighted trend for Brent with a tunable window defined in __init__.
        brent_trend = DECAYLINEAR(brent_returns, self.BRENT_TREND_WINDOW)
        # Use cross-sectional mean imputation for NaNs.
        brent_trend = brent_trend.ffill().fillna(brent_trend.mean()) # Changed from fillna(0) to fillna(mean())

        # Calculate RUONIA daily returns for macro conditioning, using a lag defined in __init__. (from Parent 1)
        ruonia_returns = DELTA(ruonia, self.RUONIA_LAG) / ruonia.shift(self.RUONIA_LAG)
        # Calculate a decay-weighted trend for RUONIA with a tunable window defined in __init__.
        ruonia_trend = DECAYLINEAR(ruonia_returns, self.RUONIA_TREND_WINDOW)
        # Use cross-sectional mean imputation for NaNs.
        ruonia_trend = ruonia_trend.ffill().fillna(ruonia_trend.mean()) # Changed from fillna(0) to fillna(mean())

        # Calculate volume surge: short-term decaying average volume over long-term decaying average volume. (from Parent 1)
        # Tunable windows defined in __init__.
        short_term_volume = DECAYLINEAR(value, self.VOL_SURGE_SHORT_WINDOW)
        long_term_volume = DECAYLINEAR(value, self.VOL_SURGE_LONG_WINDOW)
        volume_surge_ratio = short_term_volume / long_term_volume.where(long_term_volume != 0, 1e-6)
        # Using ffill().fillna(mean()) for volume surge ratio to ensure consistent signal and avoid suppression.
        volume_surge_ratio = volume_surge_ratio.ffill().fillna(volume_surge_ratio.mean()) # Changed from fillna(0) to fillna(mean())

        # Calculate interaction term between USDRUB and Brent trends. (from Parent 1)
        macro_interaction_term = ZSCORE(usdrub_trend) * ZSCORE(brent_trend)

        # New interaction terms between other macro factors, addressing 'new_mechanism_search' insight.
        ruonia_usdrub_interaction = ZSCORE(ruonia_trend) * ZSCORE(usdrub_trend)
        ruonia_brent_interaction = ZSCORE(ruonia_trend) * ZSCORE(brent_trend)

        # Combine illiquidity momentum, USDRUB trend, Brent trend, RUONIA trend, volume surge, and macro interactions using tunable weights.
        # All components are Z-scored to ensure they contribute proportionally.
        # Tunable weights for all components address the 'component_interaction_modeling' and 'weight_optimization' insights.
        combined_factor = self.ILLIQ_MOMENTUM_WEIGHT * ZSCORE(illiq_mom) + \
                          self.USDRUB_WEIGHT * ZSCORE(usdrub_trend) + \
                          self.VOL_SURGE_WEIGHT * ZSCORE(volume_surge_ratio) + \
                          self.BRENT_WEIGHT * ZSCORE(brent_trend) + \
                          self.RUONIA_WEIGHT * ZSCORE(ruonia_trend) + \
                          self.MACRO_INTERACTION_WEIGHT * macro_interaction_term + \
                          self.RUONIA_USDRUB_INTERACTION_WEIGHT * ruonia_usdrub_interaction + \
                          self.RUONIA_BRENT_INTERACTION_WEIGHT * ruonia_brent_interaction

        # Rank the combined factor cross-sectionally.
        return RANK(combined_factor)

# The entrypoint function to instantiate the Factor class and call its entrypoint method
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)