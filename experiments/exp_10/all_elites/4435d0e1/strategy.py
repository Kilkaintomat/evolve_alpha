from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, DECAYLINEAR, DELTA, ZSCORE, LOG

# Placeholder for Optuna-like suggestion functions. In a real harness, these would come from Optuna.
class OptunaHelper:
    def suggest_int(self, name, low, high, step=1):
        # For static execution, return a default value within the range.
        # Removed hardcoded bias for 'usdrub_lag' to allow full exploration of its range.
        if name == "illiq_mom_long_window": # Default for initial run
            return 200
        if name == "illiq_mom_short_window": # Default for initial run
            return 40
        if name == "usdrub_trend_window": # Default for initial run
            return 40
        if name == "usdrub_lag": # Removed hardcoded bias to allow full exploration
            return (low + high) // 2
        if name == "vol_surge_short_window": # Default for initial run
            return 20
        if name == "vol_surge_long_window": # Default for initial run
            return 60
        if name == "brent_trend_window": # Default for initial run
            return 40
        if name == "brent_lag": # Default for initial run
            return 5
        if name == "ruonia_trend_window": # Default for initial run
            return 25
        if name == "ruonia_lag": # Default for initial run
            return 2
        if name == "parkinson_vol_window": # Default for initial run
            return 60
        return (low + high) // 2

    def suggest_float(self, name, low, high, step=None):
        # For static execution, return a default value within the range.
        if name == "illiq_momentum_weight": # Bias ILLIQ_MOMENTUM_WEIGHT based on 'initial_parameter_values' insight
            return max(0.4, (low + high) / 2.0)
        if name == "usdrub_weight": # Default for initial run
            return 0.5
        if name == "vol_surge_weight": # Default for initial run
            return 0.2
        if name == "brent_weight": # Default for initial run
            return 0.3
        if name == "ruonia_weight": # Default for initial run
            return 0.15
        if name == "macro_interaction_weight": # Default for initial run
            return 0.3
        if name == "parkinson_vol_weight": # Default for initial run
            return 0.15
        if name == "illiq_scale_constant": # Default for initial run
            return 1.5
        return (low + high) / 2.0

# Instantiate the helper for parameter suggestions
optuna_helper = OptunaHelper()

class Factor:
    def __init__(self):
        # Tunable window lengths for illiquidity momentum and USDRUB trend and volume surge
        # These parameters are now exposed for optimization to improve signal responsiveness and stability.
        # Expanded ranges for illiquidity momentum based on 'parameter_range_rigidity' insight
        self.ILLIQ_MOM_LONG_WINDOW = optuna_helper.suggest_int("illiq_mom_long_window", 100, 300) # Tunable long window for illiquidity momentum, expanded range for exploration
        self.ILLIQ_MOM_SHORT_WINDOW = optuna_helper.suggest_int("illiq_mom_short_window", 20, 90) # Tunable short window for illiquidity momentum, expanded range for exploration
        self.ILLIQ_MOMENTUM_WEIGHT = optuna_helper.suggest_float("illiq_momentum_weight", 0.4, 0.7) # Tunable weight for illiquidity momentum component, lower bound increased

        self.USDRUB_TREND_WINDOW = optuna_helper.suggest_int("usdrub_trend_window", 20, 60) # Tunable window for calculating the USDRUB trend, exploring a wider range
        self.USDRUB_LAG = optuna_helper.suggest_int("usdrub_lag", 3, 10) # Tunable lag for USDRUB returns to capture delayed impact, broadened range based on 'parameter_range_tuning' insight, default biased
        self.USDRUB_WEIGHT = optuna_helper.suggest_float("usdrub_weight", 0.3, 0.7) # Tunable weight for USDRUB trend in the combined factor, exploring a wider range

        self.VOL_SURGE_SHORT_WINDOW = optuna_helper.suggest_int("vol_surge_short_window", 15, 30) # Tunable short window for volume surge, to capture recent spikes
        self.VOL_SURGE_LONG_WINDOW = optuna_helper.suggest_int("vol_surge_long_window", 50, 90) # Tunable long window for volume surge, to establish a baseline
        self.VOL_SURGE_WEIGHT = optuna_helper.suggest_float("vol_surge_weight", 0.1, 0.3) # Tunable weight for volume surge in the combined factor, exploring a wider range

        # New parameter for Brent oil trend, based on 'macro_factor_expansion' insight
        self.BRENT_TREND_WINDOW = optuna_helper.suggest_int("brent_trend_window", 20, 60) # Tunable window for Brent oil trend
        self.BRENT_LAG = optuna_helper.suggest_int("brent_lag", 3, 10) # Tunable lag for Brent oil returns
        self.BRENT_WEIGHT = optuna_helper.suggest_float("brent_weight", 0.1, 0.5) # Tunable weight for Brent trend in the combined factor

        # New parameter for RUONIA trend, based on 'missing_macro_element' insight
        self.RUONIA_TREND_WINDOW = optuna_helper.suggest_int("ruonia_trend_window", 20, 60) # Tunable window for RUONIA trend
        self.RUONIA_LAG = optuna_helper.suggest_int("ruonia_lag", 1, 7) # Tunable lag for RUONIA returns
        self.RUONIA_WEIGHT = optuna_helper.suggest_float("ruonia_weight", 0.05, 0.3) # Tunable weight for RUONIA trend

        # New parameter for macro interaction weight
        self.MACRO_INTERACTION_WEIGHT = optuna_helper.suggest_float("macro_interaction_weight", 0.1, 0.5) # Tunable weight for the interaction between USDRUB and Brent

        # New parameters for Parkinson's volatility, based on 'new_mechanism_search' insight
        self.PARKINSON_VOL_WINDOW = optuna_helper.suggest_int("parkinson_vol_window", 20, 90) # Tunable window for smoothing Parkinson's volatility, expanded range
        self.PARKINSON_VOL_WEIGHT = optuna_helper.suggest_float("parkinson_vol_weight", 0.05, 0.25) # Tunable weight for Parkinson's volatility in the combined factor

        # New tunable constant for illiquidity scaling, refined range
        # Narrowing the range for better fine-tuning based on 'illiquidity_scaling_mechanism' insight.
        self.ILLIQ_SCALE_CONSTANT = optuna_helper.suggest_float("illiq_scale_constant", 1.0, 2.0) # Tunable exponent for illiquidity scaling to control non-linear amplification

    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        ret = panel["ret"].unstack("secid") # дневные доходности бумаг
        value = panel["value"].unstack("secid") # дневной оборот в рублях
        usdrub = panel["usdrub"].unstack("secid") # курс доллар-рубль как макро-фактор
        brent = panel["brent"].unstack("secid") # цена нефти Brent как макро-фактор, added based on 'macro_factor_expansion' insight
        ruonia = panel["ruonia"].unstack("secid") # RUONIA rate as macro-factor, added based on 'missing_macro_element' insight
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

        # Calculate USDRUB daily returns for macro conditioning, using a lag defined in __init__.S
        usdrub_returns = DELTA(usdrub, self.USDRUB_LAG) / usdrub.shift(self.USDRUB_LAG)
        # Calculate a decay-weighted trend for USDRUB with a tunable window defined in __init__.S
        usdrub_trend = DECAYLINEAR(usdrub_returns, self.USDRUB_TREND_WINDOW)
        
        # Calculate Brent oil daily returns for macro conditioning, using a lag defined in __init__.
        # This is a new component based on the 'macro_factor_expansion' insight.
        brent_returns = DELTA(brent, self.BRENT_LAG) / brent.shift(self.BRENT_LAG)
        # Calculate a decay-weighted trend for Brent with a tunable window defined in __init__.
        brent_trend = DECAYLINEAR(brent_returns, self.BRENT_TREND_WINDOW)
        
        # Calculate RUONIA daily returns for macro conditioning, using a lag defined in __init__.
        # This is a new component based on the 'missing_macro_element' insight.
        ruonia_returns = DELTA(ruonia, self.RUONIA_LAG) / ruonia.shift(self.RUONIA_LAG)
        # Calculate a decay-weighted trend for RUONIA with a tunable window defined in __init__.
        ruonia_trend = DECAYLINEAR(ruonia_returns, self.RUONIA_TREND_WINDOW)
        
        # Calculate volume surge: short-term decaying average volume over long-term decaying average volume.
        # Tunable windows defined in __init__.
        short_term_volume = DECAYLINEAR(value, self.VOL_SURGE_SHORT_WINDOW)
        long_term_volume = DECAYLINEAR(value, self.VOL_SURGE_LONG_WINDOW)
        volume_surge_ratio = short_term_volume / long_term_volume.where(long_term_volume != 0, 1e-6)

        # Calculate Parkinson's volatility as a new path quality metric, based on 'new_mechanism_search' insight.
        # LOG(high/low) is a proxy for daily return range, smoothed using DECAYLINEAR with a tunable window.
        parkinson_volatility = DECAYLINEAR(LOG(high / low), self.PARKINSON_VOL_WINDOW)

        # Calculate interaction term between USDRUB and Brent trends, addressing 'macro_interaction_modeling' insight.
        macro_interaction_term = ZSCORE(usdrub_trend) * ZSCORE(brent_trend)

        # Normalize all components using ZSCORE before combining. Handle NaNs by ffill then fillna(0) for robustness.
        # This addresses the 'fill_na_strategy' insight by providing a more robust imputation.
        zscored_illiq_mom = ZSCORE(illiq_mom).ffill().fillna(0)
        zscored_usdrub_trend = ZSCORE(usdrub_trend).ffill().fillna(0)
        zscored_brent_trend = ZSCORE(brent_trend).ffill().fillna(0)
        zscored_ruonia_trend = ZSCORE(ruonia_trend).ffill().fillna(0)
        zscored_volume_surge_ratio = ZSCORE(volume_surge_ratio).ffill().fillna(0)
        zscored_parkinson_volatility = ZSCORE(parkinson_volatility).ffill().fillna(0)
        zscored_macro_interaction_term = ZSCORE(macro_interaction_term).ffill().fillna(0)

        # Combine all components using tunable weights. 'component_weight_optimization' is addressed by weights.
        combined_factor = (
            self.ILLIQ_MOMENTUM_WEIGHT * zscored_illiq_mom +
            self.USDRUB_WEIGHT * zscored_usdrub_trend +
            self.VOL_SURGE_WEIGHT * zscored_volume_surge_ratio +
            self.BRENT_WEIGHT * zscored_brent_trend +
            self.RUONIA_WEIGHT * zscored_ruonia_trend +
            self.MACRO_INTERACTION_WEIGHT * zscored_macro_interaction_term +
            self.PARKINSON_VOL_WEIGHT * zscored_parkinson_volatility # Add new Parkinson's volatility component
        )

        # Rank the combined factor cross-sectionally.
        return RANK(combined_factor)

# The entrypoint function to instantiate the Factor class and call its entrypoint method
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)