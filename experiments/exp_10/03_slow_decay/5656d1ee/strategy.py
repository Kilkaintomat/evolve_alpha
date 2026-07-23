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
        # Tunable window lengths for illiquidity momentum and USDRUB trend and volume surge
        # These parameters are now exposed for optimization to improve signal responsiveness and stability.
        # Adjusted ranges for illiquidity momentum based on 'decaylinear_window_ranges' insight, focusing on shorter to medium terms.
        self.ILLIQ_MOM_LONG_WINDOW = optuna_helper.suggest_int("illiq_mom_long_window", 60, 180) # Tunable long window for illiquidity momentum, narrowed range
        self.ILLIQ_MOM_SHORT_WINDOW = optuna_helper.suggest_int("illiq_mom_short_window", 15, 60) # Tunable short window for illiquidity momentum, narrowed range
        self.ILLIQ_MOMENTUM_WEIGHT = optuna_helper.suggest_float("illiq_momentum_weight", 0.4, 0.7) # Tunable weight for illiquidity momentum component, lower bound increased

        self.USDRUB_TREND_WINDOW = optuna_helper.suggest_int("usdrub_trend_window", 20, 60) # Tunable window for calculating the USDRUB trend, exploring a wider range
        self.USDRUB_LAG = optuna_helper.suggest_int("usdrub_lag", 3, 10) # Tunable lag for USDRUB returns to capture delayed impact, broadened range based on 'parameter_range_tuning' insight, default biased
        self.USDRUB_WEIGHT = optuna_helper.suggest_float("usdrub_weight", 0.3, 0.7) # Tunable weight for USDRUB trend in the combined factor, exploring a wider range

        self.VOL_SURGE_SHORT_WINDOW = optuna_helper.suggest_int("vol_surge_short_window", 15, 30) # Tunable short window for volume surge, to capture recent spikes
        self.VOL_SURGE_LONG_WINDOW = optuna_helper.suggest_int("vol_surge_long_window", 50, 90) # Tunable long window for volume surge, to establish a baseline
        self.VOL_SURGE_WEIGHT = optuna_helper.suggest_float("vol_surge_weight", 0.1, 0.3) # Tunable weight for volume surge in the combined factor, exploring a wider range

        # Removed Brent and RUONIA trend parameters based on 'macro_factor_redundancy' insight.

        # Removed macro interaction weight as Brent was removed.

        # Removed Parkinson's volatility parameters based on 'parkinson_volatility_impact' insight.

        # New tunable constant for illiquidity scaling, refined range
        self.ILLIQ_SCALE_CONSTANT = optuna_helper.suggest_float("illiq_scale_constant", 1.5, 2.5) # Tunable exponent for illiquidity scaling to control non-linear amplification

    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        ret = panel["ret"].unstack("secid") # дневные доходности бумаг
        value = panel["value"].unstack("secid") # дневной оборот в рублях
        usdrub = panel["usdrub"].unstack("secid") # курс доллар-рубль как макро-фактор
        # Brent and RUONIA removed based on 'macro_factor_redundancy' insight.
        # high = panel["high"].unstack("secid") # daily high price, removed with Parkinson's volatility
        # low = panel["low"].unstack("secid") # daily low price, removed with Parkinson's volatility

        # Calculate Amihud illiquidity: |return| per ruble of volume
        # Handle division by zero by using .where(value > 0) to avoid infinite values.
        # Simplified NaN handling for illiq_unscaled, addressing 'fill_na_strategy' slightly.
        illiq_unscaled = ret.abs() / value.where(value > 0).replace(0, np.nan)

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

        # Calculate USDRUB daily returns for macro conditioning, using a lag defined in __init__.S
        usdrub_returns = DELTA(usdrub, self.USDRUB_LAG) / usdrub.shift(self.USDRUB_LAG)
        # Calculate a decay-weighted trend for USDRUB with a tunable window defined in __init__.S
        usdrub_trend = DECAYLINEAR(usdrub_returns, self.USDRUB_TREND_WINDOW)
        # Removed Brent and RUONIA trend calculations based on 'macro_factor_redundancy' insight.

        # Calculate volume surge: short-term decaying average volume over long-term decaying average volume.
        # Tunable windows defined in __init__.S
        short_term_volume = DECAYLINEAR(value, self.VOL_SURGE_SHORT_WINDOW)
        long_term_volume = DECAYLINEAR(value, self.VOL_SURGE_LONG_WINDOW)
        volume_surge_ratio = short_term_volume / long_term_volume.where(long_term_volume != 0, 1e-6)

        # Removed Parkinson's volatility calculation based on 'parkinson_volatility_impact' insight.
        # Removed interaction term between USDRUB and Brent trends as Brent was removed.

        # Normalize all components using ZSCORE before combining. Improved NaN handling, addressing 'fill_na_strategy' insight.
        zscored_illiq_mom = ZSCORE(illiq_mom).fillna(method='ffill').fillna(0)
        zscored_usdrub_trend = ZSCORE(usdrub_trend).fillna(method='ffill').fillna(0)
        zscored_volume_surge_ratio = ZSCORE(volume_surge_ratio).fillna(method='ffill').fillna(0)
        # Removed zscored_brent_trend, zscored_ruonia_trend, zscored_macro_interaction_term, zscored_parkinson_volatility.

        # Combine all components using tunable weights. 'component_weight_optimization' is addressed by weights.
        combined_factor = (
            self.ILLIQ_MOMENTUM_WEIGHT * zscored_illiq_mom +
            self.USDRUB_WEIGHT * zscored_usdrub_trend +
            self.VOL_SURGE_WEIGHT * zscored_volume_surge_ratio
        )

        # Rank the combined factor cross-sectionally.
        return RANK(combined_factor)

# The entrypoint function to instantiate the Factor class and call its entrypoint method
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)