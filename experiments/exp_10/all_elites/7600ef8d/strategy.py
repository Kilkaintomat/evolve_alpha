from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, DECAYLINEAR, DELTA, ZSCORE, LOG

# Placeholder for Optuna-like suggestion functions. In a real harness, these would come from Optuna.
class OptunaHelper:
    def suggest_int(self, name, low, high, step=1):
        # For static execution, return a default value within the range.
        if name == "usdrub_lag": # Bias USDRUB_LAG based on 'initial_parameter_values' insight
            return 5
        return (low + high) // 2

    def suggest_float(self, name, low, high, step=None):
        # For static execution, return a default value within the range.
        if name == "illiq_momentum_weight": # Bias ILLIQ_MOMENTUM_WEIGHT based on 'initial_parameter_values' insight
            return max(0.4, (low + high) / 2.0)
        return (low + high) / 2.0

# Instantiate the helper for parameter suggestions
optuna_helper = OptunaHelper()

class Factor:
    def __init__(self):
        # Tunable window lengths for illiquidity momentum
        self.ILLIQ_MOM_LONG_WINDOW = optuna_helper.suggest_int("illiq_mom_long_window", 100, 300) # Tunable long window for illiquidity momentum
        self.ILLIQ_MOM_SHORT_WINDOW = optuna_helper.suggest_int("illiq_mom_short_window", 20, 90) # Tunable short window for illiquidity momentum
        self.ILLIQ_MOMENTUM_WEIGHT = optuna_helper.suggest_float("illiq_momentum_weight", 0.4, 0.7) # Tunable weight for illiquidity momentum component, lower bound increased

        # Tunable windows for volume surge, adjusted to narrower ranges for responsiveness.
        self.VOL_SURGE_SHORT_WINDOW = optuna_helper.suggest_int("vol_surge_short_window", 10, 25) # Tunable short window for volume surge
        self.VOL_SURGE_LONG_WINDOW = optuna_helper.suggest_int("vol_surge_long_window", 40, 70) # Tunable long window for volume surge
        self.VOL_SURGE_WEIGHT = optuna_helper.suggest_float("vol_surge_weight", 0.1, 0.3) # Tunable weight for volume surge in the combined factor

        # New parameters for volume pressure factor, capturing price-volume interaction.
        self.VOL_PRESSURE_WINDOW = optuna_helper.suggest_int("vol_pressure_window", 10, 50) # Tunable window for smoothing volume pressure
        self.VOL_PRESSURE_WEIGHT = optuna_helper.suggest_float("vol_pressure_weight", 0.1, 0.4) # Tunable weight for volume pressure in the combined factor

        # Tunable constant for illiquidity scaling
        self.ILLIQ_SCALE_CONSTANT = optuna_helper.suggest_float("illiq_scale_constant", 1.5, 2.5) # Tunable exponent for illiquidity scaling to control non-linear amplification

    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        ret = panel["ret"].unstack("secid") # дневные доходности бумаг
        value = panel["value"].unstack("secid") # дневной оборот в рублях
        close = panel["close"].unstack("secid") # raw close price, used for volume pressure
        vwap = panel["vwap"].unstack("secid") # volume-weighted average price, used for volume pressure

        # Calculate Amihud illiquidity: |return| per ruble of volume
        illiq_unscaled = ret.abs() / value.where(value > 0, 1e-6) # |доходность| на рубль оборота (handle division by zero)

        # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
        iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
        iqr = iqr.where(iqr != 0, 1e-6) # Ensure IQR is not zero
        illiq = (illiq_unscaled * (1 / iqr))**self.ILLIQ_SCALE_CONSTANT # Tunable constant applied here

        # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
        long_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_LONG_WINDOW) # Декайно-взвешенная средняя неликвидность за более долгий период
        short_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_SHORT_WINDOW) # Декайно-взвешенная средняя неликвидность за короткий период
        illiq_mom = long_term_illiq_mean - short_term_illiq_mean

        # Calculate volume surge: short-term decaying average volume over long-term decaying average volume.
        short_term_volume = DECAYLINEAR(value, self.VOL_SURGE_SHORT_WINDOW)
        long_term_volume = DECAYLINEAR(value, self.VOL_SURGE_LONG_WINDOW)
        volume_surge_ratio = short_term_volume / long_term_volume.where(long_term_volume != 0, 1e-6)

        # Calculate volume pressure factor: (close - vwap) smoothed with DECAYLINEAR.
        # This captures the average aggression of buyers vs. sellers within the bar.
        volume_pressure = DECAYLINEAR(close - vwap, self.VOL_PRESSURE_WINDOW)

        # Normalize all components using ZSCORE before combining. Fill NaNs with 0 after Z-scoring.
        zscored_illiq_mom = ZSCORE(illiq_mom).fillna(0)
        zscored_volume_surge_ratio = ZSCORE(volume_surge_ratio).fillna(0)
        zscored_volume_pressure = ZSCORE(volume_pressure).fillna(0)

        # Combine all components using tunable weights.
        combined_factor = (
            self.ILLIQ_MOMENTUM_WEIGHT * zscored_illiq_mom +
            self.VOL_SURGE_WEIGHT * zscored_volume_surge_ratio +
            self.VOL_PRESSURE_WEIGHT * zscored_volume_pressure # Add new volume pressure component
        )

        # Rank the combined factor cross-sectionally.
        return RANK(combined_factor)

# The entrypoint function to instantiate the Factor class and call its entrypoint method
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)