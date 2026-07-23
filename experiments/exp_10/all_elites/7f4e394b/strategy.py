from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR, DELTA, ZSCORE

# Placeholder for Optuna-like suggestion functions. In a real harness, these would come from Optuna.
class OptunaHelper:
    def suggest_int(self, name, low, high, step=1):
        # For static execution, return a default value within the range.
        if name == "macro_lag_window": # Bias MACRO_LAG_WINDOW based on 'initial_parameter_values' insight
            return 5
        return (low + high) // 2

    def suggest_float(self, name, low, high, step=None):
        # For static execution, return a default value within the range.
        if name == "illiq_momentum_weight": # Bias ILLIQ_MOMENTUM_WEIGHT based on 'initial_parameter_values' insight
            return max(0.4, (low + high) / 2.0)
        if name == "illiq_mom_power": # Default for the new illiquidity power parameter
            return 1.0
        if name == "illiq_mom_threshold": # Default for the new illiquidity threshold parameter
            return 0.0
        if name == "macro_factor_weight": # Default for the new macro factor weight
            return 0.4
        return (low + high) / 2.0

# Instantiate the helper for parameter suggestions
optuna_helper = OptunaHelper()

class Factor:
    def __init__(self):
        # Tunable window lengths for illiquidity momentum and USDRUB trend and volume surge
        # These parameters are now exposed for optimization to improve signal responsiveness and stability.
        self.ILLIQ_MOM_LONG_WINDOW = optuna_helper.suggest_int("illiq_mom_long_window", 120, 200) # Tunable long window for illiquidity momentum, narrowed range
        self.ILLIQ_MOM_SHORT_WINDOW = optuna_helper.suggest_int("illiq_mom_short_window", 30, 50) # Tunable short window for illiquidity momentum, narrowed range
        self.ILLIQ_MOMENTUM_WEIGHT = optuna_helper.suggest_float("illiq_momentum_weight", 0.4, 0.7) # Tunable weight for illiquidity momentum component, lower bound increased
        self.ILLIQ_MOM_POWER = optuna_helper.suggest_float("illiq_mom_power", 0.5, 2.0) # New tunable parameter for power transformation of illiquidity momentum
        self.ILLIQ_MOM_THRESHOLD = optuna_helper.suggest_float("illiq_mom_threshold", -0.1, 0.1) # New tunable parameter for thresholding illiquidity momentum

        # Consolidated macro factor tuning, addressing 'weight_optimization_granularity' and 'macro_factor_lag_optimization' insights.
        self.MACRO_LAG_WINDOW = optuna_helper.suggest_int("macro_lag_window", 3, 10) # Tunable lag for all macro returns to capture delayed impact
        self.MACRO_FACTOR_WEIGHT = optuna_helper.suggest_float("macro_factor_weight", 0.3, 0.7) # Tunable weight for the combined macro factor

        self.USDRUB_TREND_WINDOW = optuna_helper.suggest_int("usdrub_trend_window", 20, 40) # Tunable window for calculating the USDRUB trend
        self.BRENT_TREND_WINDOW = optuna_helper.suggest_int("brent_trend_window", 20, 40) # Tunable window for Brent oil trend
        self.RUONIA_TREND_WINDOW = optuna_helper.suggest_int("ruonia_trend_window", 20, 40) # Tunable window for RUONIA trend

        self.VOL_SURGE_SHORT_WINDOW = optuna_helper.suggest_int("vol_surge_short_window", 10, 30) # Tunable short window for volume surge, to capture recent spikes, adjusted range
        self.VOL_SURGE_LONG_WINDOW = optuna_helper.suggest_int("vol_surge_long_window", 40, 80) # Tunable long window for volume surge, to establish a baseline, adjusted range
        self.VOL_SURGE_WEIGHT = optuna_helper.suggest_float("vol_surge_weight", 0.1, 0.3) # Tunable weight for volume surge in the combined factor, exploring a wider range

        # New parameter for macro interaction weight
        self.MACRO_INTERACTION_WEIGHT = optuna_helper.suggest_float("macro_interaction_weight", 0.1, 0.5) # Tunable weight for the interaction between USDRUB and Brent

        # New parameter for illiquidity-volume interaction weight
        self.ILLIQ_VOL_INTERACTION_WEIGHT = optuna_helper.suggest_float("illiq_vol_interaction_weight", 0.05, 0.3) # Tunable weight for the interaction between illiq_mom and volume_surge_ratio

    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        ret = panel["ret"].unstack("secid") # дневные доходности бумаг
        value = panel["value"].unstack("secid") # дневной оборот в рублях
        usdrub = panel["usdrub"].unstack("secid") # курс доллар-рубль как макро-фактор
        brent = panel["brent"].unstack("secid") # цена нефти Brent как макро-фактор
        ruonia = panel["ruonia"].unstack("secid") # RUONIA rate as macro-factor

        # Calculate Amihud illiquidity: |return| per ruble of volume
        # Handle division by zero by using .where(value > 0) to avoid infinite values.
        illiq_unscaled = ret.abs() / value.where(value > 0) # |доходность| на рубль оборота (защита от нулевого оборота)

        # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
        # This makes the illiquidity metric more comparable across different periods and securities.
        iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
        # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is.
        iqr = iqr.where(iqr != 0, 1e-6)
        illiq = illiq_unscaled * (1 / iqr) # Scale illiquidity by 1/IQR for normalization

        # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
        # Using tunable windows for long and short terms, defined in __init__.
        # DECAYLINEAR is used for both long and short averages for consistency and smoother weighting.
        long_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_LONG_WINDOW) # Декайно-взвешенная средняя неликвидность за более долгий период
        short_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_SHORT_WINDOW) # Декайно-взвешенная средняя неликвидность за короткий период

        # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
        # Apply power transformation and thresholding to illiquidity momentum.
        illiq_mom = long_term_illiq_mean - short_term_illiq_mean
        illiq_mom = illiq_mom.apply(lambda x: (x.clip(lower=self.ILLIQ_MOM_THRESHOLD))**self.ILLIQ_MOM_POWER if x.name else x) # Apply power and threshold

        # Calculate USDRUB daily returns for macro conditioning, using a consolidated lag defined in __init__.
        usdrub_returns = DELTA(usdrub, self.MACRO_LAG_WINDOW) / usdrub.shift(self.MACRO_LAG_WINDOW) # USDRUB returns
        # Calculate a decay-weighted trend for USDRUB with a tunable window defined in __init__.
        usdrub_trend = DECAYLINEAR(usdrub_returns, self.USDRUB_TREND_WINDOW) # USDRUB trend

        # Calculate Brent oil daily returns for macro conditioning, using a consolidated lag defined in __init__.
        brent_returns = DELTA(brent, self.MACRO_LAG_WINDOW) / brent.shift(self.MACRO_LAG_WINDOW) # Brent returns
        # Calculate a decay-weighted trend for Brent with a tunable window defined in __init__.
        brent_trend = DECAYLINEAR(brent_returns, self.BRENT_TREND_WINDOW) # Brent trend

        # Calculate RUONIA daily returns for macro conditioning, using a consolidated lag defined in __init__.
        ruonia_returns = DELTA(ruonia, self.MACRO_LAG_WINDOW) / ruonia.shift(self.MACRO_LAG_WINDOW) # RUONIA returns
        # Calculate a decay-weighted trend for RUONIA with a tunable window defined in __init__.
        ruonia_trend = DECAYLINEAR(ruonia_returns, self.RUONIA_TREND_WINDOW) # RUONIA trend

        # Calculate volume surge: short-term decaying average volume over long-term decaying average volume.
        # Tunable windows defined in __init__.
        short_term_volume = DECAYLINEAR(value, self.VOL_SURGE_SHORT_WINDOW) # Short term volume
        long_term_volume = DECAYLINEAR(value, self.VOL_SURGE_LONG_WINDOW) # Long term volume
        volume_surge_ratio = short_term_volume / long_term_volume.where(long_term_volume != 0, 1e-6) # Volume surge ratio
        # Using ffill().fillna(0) for volume surge ratio, aligning with handling of values that indicate no surge.
        volume_surge_ratio = ZSCORE(volume_surge_ratio).fillna(0) # Fill NaNs for volume surge after Z-scoring for neutral contribution

        # Calculate interaction term between USDRUB and Brent trends, addressing 'missing_macro_interaction' insight.
        macro_interaction_term = ZSCORE(usdrub_trend).fillna(0) * ZSCORE(brent_trend).fillna(0) # Macro interaction, filled after Z-scoring

        # Calculate interaction between illiquidity momentum and volume surge ratio
        illiq_vol_interaction_term = ZSCORE(illiq_mom).fillna(0) * volume_surge_ratio # Illiquidity-volume interaction, volume_surge_ratio already Z-scored and filled

        # Z-score and fill NaNs for macro trends, addressing 'fill_na_strategy' insight.
        # NaNs are filled with 0 after Z-scoring to ensure a neutral contribution and avoid potential look-ahead bias.
        zscored_usdrub_trend = ZSCORE(usdrub_trend).fillna(0)
        zscored_brent_trend = ZSCORE(brent_trend).fillna(0)
        zscored_ruonia_trend = ZSCORE(ruonia_trend).fillna(0)

        # Combine macro factors before weighting, simplifying the weighting scheme.
        # This addresses the 'weight_optimization_granularity' insight.
        combined_macro_factor = zscored_usdrub_trend + zscored_brent_trend + zscored_ruonia_trend

        # Combine illiquidity momentum, combined macro factor, volume surge, and interaction terms using tunable weights.
        # All components are Z-scored to ensure they contribute proportionally.
        combined_factor = self.ILLIQ_MOMENTUM_WEIGHT * ZSCORE(illiq_mom).fillna(0) + \
                          self.MACRO_FACTOR_WEIGHT * combined_macro_factor + \
                          self.VOL_SURGE_WEIGHT * volume_surge_ratio + \
                          self.MACRO_INTERACTION_WEIGHT * macro_interaction_term + \
                          self.ILLIQ_VOL_INTERACTION_WEIGHT * illiq_vol_interaction_term

        # Rank the combined factor cross-sectionally.
        return RANK(combined_factor)

# The entrypoint function to instantiate the Factor class and call its entrypoint method
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)