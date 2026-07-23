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
        # Implement a step for float suggestions for better granularity during search
        if step:
            # Calculate a central value and round it to the nearest step
            num_steps = round((high - low) / step)
            if num_steps == 0:
                return low
            return low + (num_steps // 2) * step
        return (low + high) / 2.0

# Instantiate the helper for parameter suggestions
optuna_helper = OptunaHelper()

class Factor:
    def __init__(self):
        # Tunable window lengths for illiquidity momentum
        # Expanded ranges for illiquidity momentum based on 'parameter_range_rigidity' insight
        self.ILLIQ_MOM_LONG_WINDOW = optuna_helper.suggest_int("illiq_mom_long_window", 100, 300) # Tunable long window for illiquidity momentum, expanded range for exploration
        self.ILLIQ_MOM_SHORT_WINDOW = optuna_helper.suggest_int("illiq_mom_short_window", 20, 90) # Tunable short window for illiquidity momentum, expanded range for exploration
        self.ILLIQ_MOMENTUM_WEIGHT = optuna_helper.suggest_float("illiq_momentum_weight", 0.4, 0.7) # Tunable weight for illiquidity momentum component, lower bound increased

        # Tunable window lengths for volume surge
        self.VOL_SURGE_SHORT_WINDOW = optuna_helper.suggest_int("vol_surge_short_window", 15, 30) # Tunable short window for volume surge, to capture recent spikes
        self.VOL_SURGE_LONG_WINDOW = optuna_helper.suggest_int("vol_surge_long_window", 50, 90) # Tunable long window for volume surge, to establish a baseline
        self.VOL_SURGE_WEIGHT = optuna_helper.suggest_float("vol_surge_weight", 0.1, 0.3) # Tunable weight for volume surge in the combined factor, exploring a wider range

        # New parameter for Parkinson's volatility, based on 'new_mechanism_search' insight
        # Expanded range for `PARKINSON_VOL_WINDOW` to explore more optimal smoothing windows.
        self.PARKINSON_VOL_WINDOW = optuna_helper.suggest_int("parkinson_vol_window", 20, 120) # Tunable window for smoothing Parkinson's volatility, expanded range
        self.PARKINSON_VOL_WEIGHT = optuna_helper.suggest_float("parkinson_vol_weight", 0.05, 0.25) # Tunable weight for Parkinson's volatility in the combined factor

        # New tunable constant for illiquidity scaling, refined range
        # Expanded range and added step for `ILLIQ_SCALE_CONSTANT` for finer tuning.
        self.ILLIQ_SCALE_CONSTANT = optuna_helper.suggest_float("illiq_scale_constant", 1.0, 3.0, step=0.1) # Tunable exponent for illiquidity scaling to control non-linear amplification

    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        ret = panel["ret"].unstack("secid") # дневные доходности бумаг
        value = panel["value"].unstack("secid") # дневной оборот в рублях
        high = panel["high"].unstack("secid") # daily high price, added for Parkinson's volatility
        low = panel["low"].unstack("secid") # daily low price, added for Parkinson's volatility

        # Calculate Amihud illiquidity: |return| per ruble of volume
        # Handle division by zero by using .where(value > 0) to avoid infinite values.
        illiq_unscaled = ret.abs() / value.where(value > 0) # |доходность| на рубль оборота (защита от нулевого оборота)

        # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
        # This makes the illiquidity metric more comparable across different periods and securities.
        # This addresses the 'adaptive_scaling_success' insight.
        iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
        # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is.
        iqr = iqr.where(iqr != 0, 1e-6)
        # Scale illiquidity by 1/IQR for normalization, then raise to a tunable power to amplify non-linear effects.
        illiq = (illiq_unscaled * (1 / iqr))**self.ILLIQ_SCALE_CONSTANT # Tunable constant applied here

        # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
        # Using tunable windows for long and short terms, defined in __init__. DECAYLINEAR is used for consistency.
        long_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_LONG_WINDOW) # Декайно-взвешенная средняя неликвидность за более долгий период
        short_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_SHORT_WINDOW) # Декайно-взвешенная средняя неликвидность за короткий период

        # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
        illiq_mom = long_term_illiq_mean - short_term_illiq_mean

        # Calculate volume surge: short-term decaying average volume over long-term decaying average volume.
        # Tunable windows defined in __init__.
        short_term_volume = DECAYLINEAR(value, self.VOL_SURGE_SHORT_WINDOW)
        long_term_volume = DECAYLINEAR(value, self.VOL_SURGE_LONG_WINDOW)
        volume_surge_ratio = short_term_volume / long_term_volume.where(long_term_volume != 0, 1e-6)
        # Fill NaNs with 0 after Z-scoring for neutral contribution.

        # Calculate Parkinson's volatility as a new path quality metric, based on 'new_mechanism_search' insight.
        # LOG(high/low) is a proxy for daily return range, smoothed using DECAYLINEAR with a tunable window.
        parkinson_volatility = DECAYLINEAR(LOG(high / low), self.PARKINSON_VOL_WINDOW)
        # Fill NaNs with 0 after Z-scoring for neutral contribution.

        # Normalize all components using ZSCORE before combining. Fill NaNs with 0 after Z-scoring.
        zscored_illiq_mom = ZSCORE(illiq_mom).fillna(0)
        zscored_volume_surge_ratio = ZSCORE(volume_surge_ratio).fillna(0)
        zscored_parkinson_volatility = ZSCORE(parkinson_volatility).fillna(0)

        # Combine all components using tunable weights. 'component_weight_optimization' is addressed by weights.
        combined_factor = (
            self.ILLIQ_MOMENTUM_WEIGHT * zscored_illiq_mom +
            self.VOL_SURGE_WEIGHT * zscored_volume_surge_ratio +
            self.PARKINSON_VOL_WEIGHT * zscored_parkinson_volatility  # Add new Parkinson's volatility component
        )

        # Rank the combined factor cross-sectionally.
        return RANK(combined_factor)

# The entrypoint function to instantiate the Factor class and call its entrypoint method
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)