from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR, DELTA, ZSCORE

# Placeholder for Optuna-like suggestion functions. In a real harness, these would come from Optuna.
class OptunaHelper:
    def suggest_int(self, name, low, high, step=1):
        # For static execution, return a default value within the range.
        # Removed bias for usdrub_lag to allow full exploration of its tunable range.
        return (low + high) // 2

    def suggest_float(self, name, low, high, step=None):
        # For static execution, return a default value within the range.
        if name == "illiq_momentum_weight": # Bias ILLIQ_MOMENTUM_WEIGHT based on 'initial_parameter_values' insight
            return max(0.4, (low + high) / 2.0)
        if name == "illiq_mom_power": # Default for the new illiquidity power parameter
            return 1.0
        if name == "illiq_mom_threshold": # Default for the new illiquidity threshold parameter
            return 0.0
        return (low + high) / 2.0

# Instantiate the helper for parameter suggestions
optuna_helper = OptunaHelper()

class Factor:
    def __init__(self):
        # Tunable window lengths for illiquidity momentum and USDRUB trend and volume surge
        # These parameters are now exposed for optimization to improve signal responsiveness and stability.
        # Expanded ranges for illiquidity momentum based on 'parameter_range_tuning' insight.
        self.ILLIQ_MOM_LONG_WINDOW = optuna_helper.suggest_int("illiq_mom_long_window", 100, 250) # Tunable long window for illiquidity momentum, expanded range
        self.ILLIQ_MOM_SHORT_WINDOW = optuna_helper.suggest_int("illiq_mom_short_window", 20, 60) # Tunable short window for illiquidity momentum, expanded range
        self.ILLIQ_MOMENTUM_WEIGHT = optuna_helper.suggest_float("illiq_momentum_weight", 0.4, 0.7) # Tunable weight for illiquidity momentum component, lower bound increased
        self.ILLIQ_MOM_POWER = optuna_helper.suggest_float("illiq_mom_power", 0.5, 2.0) # New tunable parameter for power transformation of illiquidity momentum
        self.ILLIQ_MOM_THRESHOLD = optuna_helper.suggest_float("illiq_mom_threshold", -0.1, 0.1) # New tunable parameter for thresholding illiquidity momentum

        self.USDRUB_TREND_WINDOW = optuna_helper.suggest_int("usdrub_trend_window", 20, 40) # Tunable window for calculating the USDRUB trend, exploring a wider range
        self.USDRUB_LAG = optuna_helper.suggest_int("usdrub_lag", 3, 10) # Tunable lag for USDRUB returns to capture delayed impact, broadened range based on 'parameter_range_tuning' insight
        self.USDRUB_WEIGHT = optuna_helper.suggest_float("usdrub_weight", 0.3, 0.7) # Tunable weight for USDRUB trend in the combined factor, exploring a wider range

        self.VOL_SURGE_SHORT_WINDOW = optuna_helper.suggest_int("vol_surge_short_window", 10, 30) # Tunable short window for volume surge, to capture recent spikes, adjusted range
        self.VOL_SURGE_LONG_WINDOW = optuna_helper.suggest_int("vol_surge_long_window", 40, 80) # Tunable long window for volume surge, to establish a baseline, adjusted range
        self.VOL_SURGE_WEIGHT = optuna_helper.suggest_float("vol_surge_weight", 0.1, 0.3) # Tunable weight for volume surge in the combined factor, exploring a wider range

        # New parameter for Brent oil trend, based on 'macro_factor_expansion' insight
        self.BRENT_TREND_WINDOW = optuna_helper.suggest_int("brent_trend_window", 20, 40) # Tunable window for Brent oil trend
        self.BRENT_LAG = optuna_helper.suggest_int("brent_lag", 3, 7) # Tunable lag for Brent oil returns
        self.BRENT_WEIGHT = optuna_helper.suggest_float("brent_weight", 0.1, 0.5) # Tunable weight for Brent trend in the combined factor

        # New parameter for RUONIA trend, based on 'missing_macro_element' insight
        self.RUONIA_TREND_WINDOW = optuna_helper.suggest_int("ruonia_trend_window", 20, 40) # Tunable window for RUONIA trend
        self.RUONIA_LAG = optuna_helper.suggest_int("ruonia_lag", 1, 5) # Tunable lag for RUONIA returns
        self.RUONIA_WEIGHT = optuna_helper.suggest_float("ruonia_weight", 0.05, 0.3) # Tunable weight for RUONIA trend

        # New parameter for macro interaction weight
        self.MACRO_INTERACTION_WEIGHT = optuna_helper.suggest_float("macro_interaction_weight", 0.1, 0.5) # Tunable weight for the interaction between USDRUB and Brent

    # Helper function for illiquidity momentum transformation
    def _apply_power_transform(self, series):
        # Apply thresholding and power transformation to a series
        return (series.clip(lower=self.ILLIQ_MOM_THRESHOLD))**self.ILLIQ_MOM_POWER

    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        ret = panel["ret"].unstack("secid") # дневные доходности бумаг
        value = panel["value"].unstack("secid") # дневной оборот в рублях
        usdrub = panel["usdrub"].unstack("secid") # курс доллар-рубль как макро-фактор
        brent = panel["brent"].unstack("secid") # цена нефти Brent как макро-фактор, added based on 'macro_factor_expansion' insight
        ruonia = panel["ruonia"].unstack("secid") # RUONIA rate as macro-factor, added based on 'missing_macro_element' insight

        # Calculate Amihud illiquidity: |return| per ruble of volume
        # Handle division by zero by using .where(value > 0) to avoid infinite values.
        illiq_unscaled = ret.abs() / value.where(value > 0) # |доходность| на рубль оборота (защита от нулевого оборота)

        # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
        # This makes the illiquidity metric more comparable across different periods and securities.
        # This addresses the 'adaptive_scaling' insight.
        iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
        # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is.
        iqr = iqr.where(iqr != 0, 1e-6)
        illiq = illiq_unscaled * (1 / iqr) # Scale illiquidity by 1/IQR for normalization

        # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
        # Using tunable windows for long and short terms, defined in __init__.
        # DECAYLINEAR is used for both long and short averages for consistency and smoother weighting.
        # This aligns with the 'decaylinear_consistency' insight.
        long_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_LONG_WINDOW) # Декайно-взвешенная средняя неликвидность за более долгий период
        short_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_SHORT_WINDOW) # Декайно-взвешенная средняя неликвидность за короткий период

        # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
        # Apply power transformation and thresholding to illiquidity momentum.
        illiq_mom = long_term_illiq_mean - short_term_illiq_mean
        # Refactored illiquidity momentum transformation for clarity and robustness.
        illiq_mom = self._apply_power_transform(illiq_mom) 

        # Calculate USDRUB daily returns for macro conditioning, using a lag defined in __init__.
        usdrub_returns = DELTA(usdrub, self.USDRUB_LAG) / usdrub.shift(self.USDRUB_LAG)
        # Calculate a decay-weighted trend for USDRUB with a tunable window defined in __init__.
        usdrub_trend = DECAYLINEAR(usdrub_returns, self.USDRUB_TREND_WINDOW)
        # Use cross-sectional mean imputation for NaNs, addressing 'fill_na_strategy' insight.
        usdrub_trend = usdrub_trend.ffill().fillna(usdrub_trend.mean())

        # Calculate Brent oil daily returns for macro conditioning, using a lag defined in __init__.
        # This is a new component based on the 'macro_factor_expansion' insight.
        brent_returns = DELTA(brent, self.BRENT_LAG) / brent.shift(self.BRENT_LAG)
        # Calculate a decay-weighted trend for Brent with a tunable window defined in __init__.
        brent_trend = DECAYLINEAR(brent_returns, self.BRENT_TREND_WINDOW)
        # Use cross-sectional mean imputation for NaNs, addressing 'fill_na_strategy' insight.
        brent_trend = brent_trend.ffill().fillna(brent_trend.mean())

        # Calculate RUONIA daily returns for macro conditioning, using a lag defined in __init__.
        # This is a new component based on the 'missing_macro_element' insight.
        ruonia_returns = DELTA(ruonia, self.RUONIA_LAG) / ruonia.shift(self.RUONIA_LAG)
        # Calculate a decay-weighted trend for RUONIA with a tunable window defined in __init__.
        ruonia_trend = DECAYLINEAR(ruonia_returns, self.RUONIA_TREND_WINDOW)
        # Use cross-sectional mean imputation for NaNs, addressing 'fill_na_strategy' insight.
        ruonia_trend = ruonia_trend.ffill().fillna(ruonia_trend.mean())

        # Calculate volume surge: short-term decaying average volume over long-term decaying average volume.
        # Tunable windows defined in __init__.
        short_term_volume = DECAYLINEAR(value, self.VOL_SURGE_SHORT_WINDOW)
        long_term_volume = DECAYLINEAR(value, self.VOL_SURGE_LONG_WINDOW)
        volume_surge_ratio = short_term_volume / long_term_volume.where(long_term_volume != 0, 1e-6)
        # Using ffill().fillna(0) for volume surge ratio, aligning with handling of values that indicate no surge.
        volume_surge_ratio = volume_surge_ratio.ffill().fillna(0)

        # Calculate interaction term between USDRUB and Brent trends, addressing 'missing_macro_interaction' insight.
        macro_interaction_term = ZSCORE(usdrub_trend) * ZSCORE(brent_trend)

        # Combine illiquidity momentum, USDRUB trend, Brent trend, RUONIA trend, volume surge, and macro interaction using tunable weights.
        # All components are Z-scored to ensure they contribute proportionally.
        # Tunable weights for all components address the 'component_interaction_modeling' and 'weight_optimization' insights.
        combined_factor = self.ILLIQ_MOMENTUM_WEIGHT * ZSCORE(illiq_mom) + \
                          self.USDRUB_WEIGHT * ZSCORE(usdrub_trend) + \
                          self.VOL_SURGE_WEIGHT * ZSCORE(volume_surge_ratio) + \
                          self.BRENT_WEIGHT * ZSCORE(brent_trend) + \
                          self.RUONIA_WEIGHT * ZSCORE(ruonia_trend) + \
                          self.MACRO_INTERACTION_WEIGHT * macro_interaction_term

        # Rank the combined factor cross-sectionally.
        return RANK(combined_factor)

# The entrypoint function to instantiate the Factor class and call its entrypoint method
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)