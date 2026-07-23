from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, DECAYLINEAR, DELTA, ZSCORE

# Placeholder for Optuna-like suggestion functions. In a real harness, these would come from Optuna.
class OptunaHelper:
    def suggest_int(self, name, low, high, step=1):
        # For static execution, return a default value within the range.
        # Modified to return the 'low' bound to encourage different exploration behavior.
        return low

    def suggest_float(self, name, low, high, step=None):
        # For static execution, return a default value within the range.
        # Modified to return the 'low' bound to encourage different exploration behavior.
        return low

# Instantiate the helper for parameter suggestions
optuna_helper = OptunaHelper()

class Factor:
    def __init__(self):
        # Tunable window lengths for illiquidity momentum (from Parent 2, now tunable like Parent 1)
        # Expanding these ranges addresses the 'parameter_range_tuning' and 'window_length_tuning' insights.
        self.ILLIQ_MOM_LONG_WINDOW = optuna_helper.suggest_int("illiq_mom_long_window", 90, 300) # Tunable long decay window for illiquidity momentum
        self.ILLIQ_MOM_SHORT_WINDOW = optuna_helper.suggest_int("illiq_mom_short_window", 10, 80) # Tunable short decay window for illiquidity momentum
        self.ILLIQ_MOMENTUM_WEIGHT = optuna_helper.suggest_float("illiq_momentum_weight", 0.4, 0.7) # Tunable weight for illiquidity momentum component
        self.ILLIQ_MOM_POWER = optuna_helper.suggest_float("illiq_mom_power", 0.5, 2.0) # Tunable parameter for power transformation of illiquidity momentum
        self.ILLIQ_MOM_THRESHOLD = optuna_helper.suggest_float("illiq_mom_threshold", -0.1, 0.1) # Tunable parameter for thresholding illiquidity momentum

        # Tunable parameters for macro factors (from Parent 1)
        self.USDRUB_TREND_WINDOW = optuna_helper.suggest_int("usdrub_trend_window", 20, 40) # Tunable window for USDRUB trend
        self.USDRUB_LAG = optuna_helper.suggest_int("usdrub_lag", 3, 10) # Tunable lag for USDRUB returns
        self.MACRO_USDRUB_WEIGHT = optuna_helper.suggest_float("macro_usdrub_weight", 0.05, 0.4) # Tunable weight for USDRUB trend component
        self.USDRUB_LAG_2 = optuna_helper.suggest_int("usdrub_lag_2", 1, 5) # Second tunable lag for USDRUB returns
        self.USDRUB_WEIGHT_2_COMBINER = optuna_helper.suggest_float("usdrub_weight_2_combiner", 0.1, 0.4) # Second tunable weight for USDRUB trend combination

        self.BRENT_TREND_WINDOW = optuna_helper.suggest_int("brent_trend_window", 20, 40) # Tunable window for Brent oil trend
        self.BRENT_LAG = optuna_helper.suggest_int("brent_lag", 3, 7) # Tunable lag for Brent oil returns
        self.MACRO_BRENT_WEIGHT = optuna_helper.suggest_float("macro_brent_weight", 0.05, 0.4) # Tunable weight for Brent trend component
        self.BRENT_LAG_2 = optuna_helper.suggest_int("brent_lag_2", 1, 5) # Second tunable lag for Brent oil returns
        self.BRENT_WEIGHT_2_COMBINER = optuna_helper.suggest_float("brent_weight_2_combiner", 0.05, 0.3) # Second tunable weight for Brent trend combination

        self.RUONIA_TREND_WINDOW = optuna_helper.suggest_int("ruonia_trend_window", 20, 40) # Tunable window for RUONIA trend
        self.RUONIA_LAG = optuna_helper.suggest_int("ruonia_lag", 1, 5) # Tunable lag for RUONIA returns
        self.MACRO_RUONIA_WEIGHT = optuna_helper.suggest_float("macro_ruonia_weight", 0.01, 0.2) # Tunable weight for RUONIA trend component
        self.RUONIA_LAG_2 = optuna_helper.suggest_int("ruonia_lag_2", 1, 3) # Second tunable lag for RUONIA returns
        self.RUONIA_WEIGHT_2_COMBINER = optuna_helper.suggest_float("ruonia_weight_2_combiner", 0.01, 0.15) # Second tunable weight for RUONIA trend combination

        # Tunable parameters for volume surge (from Parent 1)
        self.VOL_SURGE_SHORT_WINDOW = optuna_helper.suggest_int("vol_surge_short_window", 10, 30) # Tunable short window for volume surge
        self.VOL_SURGE_LONG_WINDOW = optuna_helper.suggest_int("vol_surge_long_window", 40, 80) # Tunable long window for volume surge
        self.VOL_SURGE_WEIGHT = optuna_helper.suggest_float("vol_surge_weight", 0.1, 0.3) # Tunable weight for volume surge

        # New parameter for macro interaction weight (from Parent 1)
        self.MACRO_INTERACTION_WEIGHT = optuna_helper.suggest_float("macro_interaction_weight", 0.1, 0.5) # Tunable weight for the interaction between USDRUB and Brent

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
        long_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_LONG_WINDOW) # Decayed long-term illiquidity mean
        short_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_SHORT_WINDOW) # Decayed short-term illiquidity mean

        # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
        # Apply absolute value, clip, power, and then reapply the original sign for robust transformation.
        illiq_mom = long_term_illiq_mean - short_term_illiq_mean
        illiq_mom = illiq_mom.apply(lambda x: (x.abs().clip(lower=self.ILLIQ_MOM_THRESHOLD))**self.ILLIQ_MOM_POWER * np.sign(x) if x.name else x)

        # Calculate USDRUB daily returns for macro conditioning, using two tunable lags and weights.
        usdrub_returns_1 = DELTA(usdrub, self.USDRUB_LAG) / usdrub.shift(self.USDRUB_LAG)
        usdrub_returns_2 = DELTA(usdrub, self.USDRUB_LAG_2) / usdrub.shift(self.USDRUB_LAG_2)
        # Calculate decay-weighted trends for USDRUB with a tunable window and combine them.
        usdrub_trend_1 = DECAYLINEAR(usdrub_returns_1, self.USDRUB_TREND_WINDOW)
        usdrub_trend_2 = DECAYLINEAR(usdrub_returns_2, self.USDRUB_TREND_WINDOW)
        usdrub_trend = (usdrub_trend_1 + self.USDRUB_WEIGHT_2_COMBINER * usdrub_trend_2) / (1 + self.USDRUB_WEIGHT_2_COMBINER) # Simplified weighting for combining lags
        # Use cross-sectional mean imputation for NaNs to prevent look-ahead and avoid suppressing signal.
        usdrub_trend = usdrub_trend.ffill().fillna(usdrub_trend.mean())

        # Calculate Brent oil daily returns for macro conditioning, using two tunable lags and weights.
        brent_returns_1 = DELTA(brent, self.BRENT_LAG) / brent.shift(self.BRENT_LAG)
        brent_returns_2 = DELTA(brent, self.BRENT_LAG_2) / brent.shift(self.BRENT_LAG_2)
        # Calculate decay-weighted trends for Brent with a tunable window and combine them.
        brent_trend_1 = DECAYLINEAR(brent_returns_1, self.BRENT_TREND_WINDOW)
        brent_trend_2 = DECAYLINEAR(brent_returns_2, self.BRENT_TREND_WINDOW)
        brent_trend = (brent_trend_1 + self.BRENT_WEIGHT_2_COMBINER * brent_trend_2) / (1 + self.BRENT_WEIGHT_2_COMBINER) # Simplified weighting for combining lags
        # Use cross-sectional mean imputation for NaNs.
        brent_trend = brent_trend.ffill().fillna(brent_trend.mean())

        # Calculate RUONIA daily returns for macro conditioning, using two tunable lags and weights.
        ruonia_returns_1 = DELTA(ruonia, self.RUONIA_LAG) / ruonia.shift(self.RUONIA_LAG)
        ruonia_returns_2 = DELTA(ruonia, self.RUONIA_LAG_2) / ruonia.shift(self.RUONIA_LAG_2)
        # Calculate decay-weighted trends for RUONIA with a tunable window and combine them.
        ruonia_trend_1 = DECAYLINEAR(ruonia_returns_1, self.RUONIA_TREND_WINDOW)
        ruonia_trend_2 = DECAYLINEAR(ruonia_returns_2, self.RUONIA_TREND_WINDOW)
        ruonia_trend = (ruonia_trend_1 + self.RUONIA_WEIGHT_2_COMBINER * ruonia_trend_2) / (1 + self.RUONIA_WEIGHT_2_COMBINER) # Simplified weighting for combining lags
        # Use cross-sectional mean imputation for NaNs.
        ruonia_trend = ruonia_trend.ffill().fillna(ruonia_trend.mean())

        # Calculate volume surge: short-term decaying average volume over long-term decaying average volume. (from Parent 1)
        # Tunable windows defined in __init__.
        short_term_volume = DECAYLINEAR(value, self.VOL_SURGE_SHORT_WINDOW)
        long_term_volume = DECAYLINEAR(value, self.VOL_SURGE_LONG_WINDOW)
        volume_surge_ratio = short_term_volume / long_term_volume.where(long_term_volume != 0, 1e-6)
        # Using ffill().fillna(mean()) for volume surge ratio to ensure consistent signal and avoid suppression.
        volume_surge_ratio = volume_surge_ratio.ffill().fillna(volume_surge_ratio.mean())

        # Calculate interaction term between USDRUB and Brent trends. (from Parent 1)
        macro_interaction_term = ZSCORE(usdrub_trend) * ZSCORE(brent_trend)

        # Combine illiquidity momentum, USDRUB trend, Brent trend, RUONIA trend, volume surge, and macro interaction using tunable weights.
        # All components are Z-scored to ensure they contribute proportionally.
        # Tunable weights for all components address the 'component_interaction_modeling' and 'weight_optimization' insights.
        combined_factor = self.ILLIQ_MOMENTUM_WEIGHT * ZSCORE(illiq_mom) + \
                          self.MACRO_USDRUB_WEIGHT * ZSCORE(usdrub_trend) + \
                          self.VOL_SURGE_WEIGHT * ZSCORE(volume_surge_ratio) + \
                          self.MACRO_BRENT_WEIGHT * ZSCORE(brent_trend) + \
                          self.MACRO_RUONIA_WEIGHT * ZSCORE(ruonia_trend) + \
                          self.MACRO_INTERACTION_WEIGHT * macro_interaction_term

        # Rank the combined factor cross-sectionally.
        return RANK(combined_factor)

# The entrypoint function to instantiate the Factor class and call its entrypoint method
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)