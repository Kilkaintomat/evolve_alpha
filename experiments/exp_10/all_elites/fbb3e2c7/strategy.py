from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, DECAYLINEAR, DELTA, ZSCORE, LOG

# Placeholder for Optuna-like suggestion functions. In a real harness, these would come from Optuna.
import random

class OptunaHelper:
    def suggest_int(self, name, low, high, step=1):
        # For static execution, return a random value within the range for better exploration.
        return random.randint(low, high)

    def suggest_float(self, name, low, high, step=None):
        # For static execution, return a random float within the range for better exploration.
        return random.uniform(low, high)

# Instantiate the helper for parameter suggestions
optuna_helper = OptunaHelper()

class Factor:
    def __init__(self):
        # Tunable window lengths for illiquidity momentum and USDRUB trend and volume surge
        # These parameters are now exposed for optimization to improve signal responsiveness and stability.
        # Narrowing ranges for illiquidity momentum based on 'parameter_range_tuning' insight
        self.ILLIQ_MOM_LONG_WINDOW = optuna_helper.suggest_int("illiq_mom_long_window", 80, 280) # Tunable long window for illiquidity momentum, expanded range for exploration
        self.ILLIQ_MOM_SHORT_WINDOW = optuna_helper.suggest_int("illiq_mom_short_window", 15, 65) # Tunable short window for illiquidity momentum, expanded range for exploration
        self.ILLIQ_MOMENTUM_WEIGHT = optuna_helper.suggest_float("illiq_momentum_weight", 0.3, 0.8) # Tunable weight for illiquidity momentum component, lower bound adjusted

        self.USDRUB_TREND_WINDOW = optuna_helper.suggest_int("usdrub_trend_window", 15, 45) # Tunable window for calculating the USDRUB trend, exploring a wider range
        self.USDRUB_LAG = optuna_helper.suggest_int("usdrub_lag", 2, 12) # Tunable lag for USDRUB returns to capture delayed impact, broadened range based on 'parameter_range_tuning' insight
        self.USDRUB_WEIGHT = optuna_helper.suggest_float("usdrub_weight", 0.2, 0.8) # Tunable weight for USDRUB trend in the combined factor, exploring a wider range

        self.VOL_SURGE_SHORT_WINDOW = optuna_helper.suggest_int("vol_surge_short_window", 10, 30) # Tunable short window for volume surge, to capture recent spikes
        self.VOL_SURGE_LONG_WINDOW = optuna_helper.suggest_int("vol_surge_long_window", 40, 80) # Tunable long window for volume surge, to establish a baseline
        self.VOL_SURGE_WEIGHT = optuna_helper.suggest_float("vol_surge_weight", 0.05, 0.35) # Tunable weight for volume surge in the combined factor, exploring a wider range

        # New parameter for Brent oil trend, based on 'macro_factor_expansion' insight
        self.BRENT_TREND_WINDOW = optuna_helper.suggest_int("brent_trend_window", 15, 45) # Tunable window for Brent oil trend, expanded range
        self.BRENT_LAG = optuna_helper.suggest_int("brent_lag", 2, 8) # Tunable lag for Brent oil returns, broadened range
        self.BRENT_WEIGHT = optuna_helper.suggest_float("brent_weight", 0.05, 0.55) # Tunable weight for Brent trend in the combined factor, exploring a wider range

        # New parameter for RUONIA trend, based on 'missing_macro_element' insight
        self.RUONIA_TREND_WINDOW = optuna_helper.suggest_int("ruonia_trend_window", 15, 45) # Tunable window for RUONIA trend, expanded range
        self.RUONIA_LAG = optuna_helper.suggest_int("ruonia_lag", 1, 6) # Tunable lag for RUONIA returns, broadened range
        self.RUONIA_WEIGHT = optuna_helper.suggest_float("ruonia_weight", 0.02, 0.35) # Tunable weight for RUONIA trend, exploring a wider range

        # New parameter for macro interaction weight
        self.MACRO_INTERACTION_WEIGHT = optuna_helper.suggest_float("macro_interaction_weight", 0.05, 0.55) # Tunable weight for the interaction between USDRUB and Brent

        # New parameter for macro ratio weight (USDRUB/Brent)
        self.MACRO_RATIO_WEIGHT = optuna_helper.suggest_float("macro_ratio_weight", 0.1, 0.4) # Tunable weight for the ratio of USDRUB and Brent trends

    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        ret = panel["ret"].unstack("secid") # дневные доходности бумаг
        value = panel["value"].unstack("secid") # дневной оборот в рублях
        usdrub = panel["usdrub"].unstack("secid") # курс доллар-рубль как макро-фактор
        brent = panel["brent"].unstack("secid") # цена нефти Brent как макро-фактор, added based on 'macro_factor_expansion' insight
        ruonia = panel["ruonia"].unstack("secid") # RUONIA rate as macro-factor, added based on 'missing_macro_element' insight

        # Calculate Amihud illiquidity: |return| per ruble of volume
        # Handle division by zero by using .where(value > 0) to avoid infinite values.
        illiq_unscaled = ret.abs() / value.where(value > 0, 1e-6) # |доходность| на рубль оборота (защита от нулевого оборота)

        # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
        # This makes the illiquidity metric more comparable across different periods and securities.
        # This addresses the 'adaptive_scaling_success' insight.
        iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
        # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is.
        iqr = iqr.where(iqr != 0, 1e-6)
        illiq = (illiq_unscaled * (1 / iqr))**2 # Scale illiquidity by 1/IQR for normalization, then square to amplify non-linear effects

        # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
        # Using tunable windows for long and short terms, defined in __init__. DECAYLINEAR is used for consistency.
        long_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_LONG_WINDOW) # Декайно-взвешенная средняя неликвидность за более долгий период
        short_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_SHORT_WINDOW) # Декайно-взвешенная средняя неликвидность за короткий период

        # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
        illiq_mom = long_term_illiq_mean - short_term_illiq_mean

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

        # Calculate interaction term between USDRUB and Brent trends, addressing 'missing_macro_interaction' insight.
        macro_interaction_term = ZSCORE(usdrub_trend) * ZSCORE(brent_trend)

        # Calculate new macro ratio term: Z-score of (USDRUB_trend / BRENT_trend)
        # Handle division by zero by adding a small epsilon to the denominator
        macro_ratio_term = ZSCORE(usdrub_trend / brent_trend.where(brent_trend != 0, 1e-6))

        # Combine illiquidity momentum, USDRUB trend, Brent trend, RUONIA trend, volume surge, macro interaction, and macro ratio using tunable weights.
        # All components are Z-scored to ensure they contribute proportionally.
        # Tunable weights for all components address the 'component_interaction_modeling' and 'weight_optimization' insights.
        combined_factor = (self.ILLIQ_MOMENTUM_WEIGHT * ZSCORE(illiq_mom) +
                           self.USDRUB_WEIGHT * ZSCORE(usdrub_trend) +
                           self.VOL_SURGE_WEIGHT * ZSCORE(volume_surge_ratio.ffill().fillna(volume_surge_ratio.mean())) +
                           self.BRENT_WEIGHT * ZSCORE(brent_trend) +
                           self.RUONIA_WEIGHT * ZSCORE(ruonia_trend) +
                           self.MACRO_INTERACTION_WEIGHT * macro_interaction_term +
                           self.MACRO_RATIO_WEIGHT * macro_ratio_term)

        # Rank the combined factor cross-sectionally.
        return RANK(combined_factor)

# The entrypoint function to instantiate the Factor class and call its entrypoint method
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)