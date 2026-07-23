from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, DECAYLINEAR, DELTA, ZSCORE, LOG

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
        # Tunable window lengths for illiquidity momentum
        # Narrowing these ranges based on 'decaylinear_window_ranges' insight to focus optimization.
        self.ILLIQ_MOM_LONG_WINDOW = optuna_helper.suggest_int("illiq_mom_long_window", 120, 200) # Tunable long window for illiquidity momentum, narrowed range
        self.ILLIQ_MOM_SHORT_WINDOW = optuna_helper.suggest_int("illiq_mom_short_window", 20, 60) # Tunable short window for illiquidity momentum, narrowed range
        self.ILLIQ_MOMENTUM_WEIGHT = optuna_helper.suggest_float("illiq_momentum_weight", 0.4, 0.7) # Tunable weight for illiquidity momentum component

        # Tunable parameters for macro factors
        self.USDRUB_TREND_WINDOW = optuna_helper.suggest_int("usdrub_trend_window", 20, 40) # Tunable window for USDRUB trend, narrowed range
        self.USDRUB_LAG = optuna_helper.suggest_int("usdrub_lag", 3, 10) # Tunable lag for USDRUB returns
        self.USDRUB_WEIGHT = optuna_helper.suggest_float("usdrub_weight", 0.3, 0.6) # Tunable weight for USDRUB trend

        self.BRENT_TREND_WINDOW = optuna_helper.suggest_int("brent_trend_window", 20, 40) # Tunable window for Brent oil trend, narrowed range
        self.BRENT_LAG = optuna_helper.suggest_int("brent_lag", 3, 7) # Tunable lag for Brent oil returns
        self.BRENT_WEIGHT = optuna_helper.suggest_float("brent_weight", 0.1, 0.4) # Tunable weight for Brent trend

        self.RUONIA_TREND_WINDOW = optuna_helper.suggest_int("ruonia_trend_window", 20, 40) # Tunable window for RUONIA trend, narrowed range
        self.RUONIA_LAG = optuna_helper.suggest_int("ruonia_lag", 1, 5) # Tunable lag for RUONIA returns
        self.RUONIA_WEIGHT = optuna_helper.suggest_float("ruonia_weight", 0.05, 0.3) # Tunable weight for RUONIA trend

        # Tunable parameters for volume surge
        self.VOL_SURGE_SHORT_WINDOW = optuna_helper.suggest_int("vol_surge_short_window", 10, 30) # Tunable short window for volume surge, narrowed range
        self.VOL_SURGE_LONG_WINDOW = optuna_helper.suggest_int("vol_surge_long_window", 40, 80) # Tunable long window for volume surge, narrowed range
        self.VOL_SURGE_WEIGHT = optuna_helper.suggest_float("vol_surge_weight", 0.1, 0.3) # Tunable weight for volume surge

        # Tunable parameter for macro interaction weight
        self.MACRO_INTERACTION_WEIGHT = optuna_helper.suggest_float("macro_interaction_weight", 0.1, 0.5) # Tunable weight for the interaction between USDRUB and Brent

        # Tunable parameters for Parkinson's volatility
        self.PARKINSON_VOL_WINDOW = optuna_helper.suggest_int("parkinson_vol_window", 20, 60) # Tunable window for smoothing Parkinson's volatility, narrowed range
        self.PARKINSON_VOL_WEIGHT = optuna_helper.suggest_float("parkinson_vol_weight", 0.05, 0.25) # Tunable weight for Parkinson's volatility

        # Tunable constant for illiquidity scaling
        self.ILLIQ_SCALE_CONSTANT = optuna_helper.suggest_float("illiq_scale_constant", 0.1, 3.5) # Tunable exponent for illiquidity scaling to control non-linear amplification

    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        ret = panel["ret"].unstack("secid") # daily returns
        value = panel["value"].unstack("secid") # daily ruble turnover
        usdrub = panel["usdrub"].unstack("secid") # USDRUB exchange rate
        brent = panel["brent"].unstack("secid") # Brent oil price index
        ruonia = panel["ruonia"].unstack("secid") # RUONIA rate
        high = panel["high"].unstack("secid") # daily high price
        low = panel["low"].unstack("secid") # daily low price

        # Calculate Amihud illiquidity: |return| per ruble of volume
        # Handle division by zero by using .where(value > 0) to avoid infinite values.
        illiq_unscaled = ret.abs() / value.where(value > 0) # |return| per ruble turnover

        # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
        # This makes the illiquidity metric more comparable across different periods and securities.
        iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
        # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is.
        iqr = iqr.where(iqr != 0, 1e-6)
        # Scale illiquidity by 1/IQR for normalization, then raise to a tunable power to amplify non-linear effects.
        illiq = (illiq_unscaled * (1 / iqr))**self.ILLIQ_SCALE_CONSTANT # Tunable constant applied here

        # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
        # Using tunable decay windows for both long and short terms, defined in __init__.
        long_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_LONG_WINDOW) # Decayed long-term illiquidity mean
        short_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_SHORT_WINDOW) # Decayed short-term illiquidity mean

        # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
        illiq_mom = long_term_illiq_mean - short_term_illiq_mean

        # Calculate USDRUB daily returns for macro conditioning, using a lag defined in __init__.
        usdrub_returns = DELTA(usdrub, self.USDRUB_LAG) / usdrub.shift(self.USDRUB_LAG)
        # Calculate a decay-weighted trend for USDRUB with a tunable window defined in __init__.
        usdrub_trend = DECAYLINEAR(usdrub_returns, self.USDRUB_TREND_WINDOW)
        usdrub_trend = usdrub_trend.ffill().fillna(0) # Use ffill().fillna(0) on raw trend before Z-scoring

        # Calculate Brent oil daily returns for macro conditioning, using a lag defined in __init__.
        brent_returns = DELTA(brent, self.BRENT_LAG) / brent.shift(self.BRENT_LAG)
        # Calculate a decay-weighted trend for Brent with a tunable window defined in __init__.
        brent_trend = DECAYLINEAR(brent_returns, self.BRENT_TREND_WINDOW)
        brent_trend = brent_trend.ffill().fillna(0) # Use ffill().fillna(0) on raw trend before Z-scoring

        # Calculate RUONIA daily returns for macro conditioning, using a lag defined in __init__.
        ruonia_returns = DELTA(ruonia, self.RUONIA_LAG) / ruonia.shift(self.RUONIA_LAG)
        # Calculate a decay-weighted trend for RUONIA with a tunable window defined in __init__.
        ruonia_trend = DECAYLINEAR(ruonia_returns, self.RUONIA_TREND_WINDOW)
        ruonia_trend = ruonia_trend.ffill().fillna(0) # Use ffill().fillna(0) on raw trend before Z-scoring

        # Calculate volume surge: short-term decaying average volume over long-term decaying average volume.
        # Tunable windows defined in __init__.
        short_term_volume = DECAYLINEAR(value, self.VOL_SURGE_SHORT_WINDOW)
        long_term_volume = DECAYLINEAR(value, self.VOL_SURGE_LONG_WINDOW)
        volume_surge_ratio = short_term_volume / long_term_volume.where(long_term_volume != 0, 1e-6)
        volume_surge_ratio = volume_surge_ratio.ffill().fillna(0) # Use ffill().fillna(0) on raw ratio before Z-scoring

        # Calculate Parkinson's volatility as a path quality metric.
        # LOG(high/low) is a proxy for daily return range, smoothed using DECAYLINEAR with a tunable window.
        parkinson_volatility = DECAYLINEAR(LOG(high / low), self.PARKINSON_VOL_WINDOW)
        parkinson_volatility = parkinson_volatility.ffill().fillna(0) # Use ffill().fillna(0) on raw volatility before Z-scoring

        # Calculate interaction term between USDRUB and Brent trends.
        macro_interaction_term = ZSCORE(usdrub_trend) * ZSCORE(brent_trend)

        # Combine illiquidity momentum, USDRUB trend, Brent trend, RUONIA trend, volume surge, Parkinson's volatility, and macro interaction using tunable weights.
        # All components are Z-scored to ensure they contribute proportionally.
        combined_factor = self.ILLIQ_MOMENTUM_WEIGHT * ZSCORE(illiq_mom) + \
                          self.USDRUB_WEIGHT * ZSCORE(usdrub_trend) + \
                          self.VOL_SURGE_WEIGHT * ZSCORE(volume_surge_ratio) + \
                          self.BRENT_WEIGHT * ZSCORE(brent_trend) + \
                          self.RUONIA_WEIGHT * ZSCORE(ruonia_trend) + \
                          self.MACRO_INTERACTION_WEIGHT * macro_interaction_term + \
                          self.PARKINSON_VOL_WEIGHT * ZSCORE(parkinson_volatility)

        # Rank the combined factor cross-sectionally.
        return RANK(combined_factor)

# The entrypoint function to instantiate the Factor class and call its entrypoint method
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)