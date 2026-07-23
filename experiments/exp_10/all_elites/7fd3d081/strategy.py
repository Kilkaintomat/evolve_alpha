from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, DECAYLINEAR, ZSCORE, DELTA

# Placeholder for Optuna-like suggestion functions. In a real harness, these would come from Optuna.
class OptunaHelper:
    def suggest_int(self, name, low, high, step=1):
        # For static execution, return a default value within the range.
        return (low + high) // 2

    def suggest_float(self, name, low, high, step=None):
        # For static execution, return a default value within the range.
        if name == "illiq_mom_scaling_factor_clip": # Bias towards smaller clip values to allow for more aggressive clipping if beneficial
            return 1e-3
        return (low + high) / 2.0

# Instantiate the helper for parameter suggestions
optuna_helper = OptunaHelper()

class Factor:
    def __init__(self):
        # Tunable window lengths for illiquidity momentum
        self.ILLIQ_MOM_LONG_DECAY = optuna_helper.suggest_int("illiq_mom_long_decay", 90, 240) # Tunable long-term decay window
        self.ILLIQ_MOM_SHORT_DECAY = optuna_helper.suggest_int("illiq_mom_short_decay", 20, 60) # Tunable short-term decay window
        # Tunable clipping for illiquidity scaling factor, range adjusted to allow for more aggressive clipping
        self.ILLIQ_MOM_SCALING_FACTOR_CLIP = optuna_helper.suggest_float("illiq_mom_scaling_factor_clip", 1e-6, 1e-2) 

        # Tunable parameters for macro factors (reintroduced for combined factor)
        self.USDRUB_TREND_WINDOW = optuna_helper.suggest_int("usdrub_trend_window", 20, 60) # Tunable window for USDRUB trend
        self.USDRUB_LAG = optuna_helper.suggest_int("usdrub_lag", 3, 15) # Tunable lag for USDRUB returns

        self.BRENT_TREND_WINDOW = optuna_helper.suggest_int("brent_trend_window", 20, 60) # Tunable window for Brent oil trend
        self.BRENT_LAG = optuna_helper.suggest_int("brent_lag", 3, 15) # Tunable lag for Brent oil returns

        self.RUONIA_TREND_WINDOW = optuna_helper.suggest_int("ruonia_trend_window", 10, 40) # Tunable window for RUONIA trend
        self.RUONIA_LAG = optuna_helper.suggest_int("ruonia_lag", 1, 7) # Tunable lag for RUONIA returns

        # New tunable weight for macro interaction with illiquidity momentum
        self.MACRO_ILLIQ_INTERACTION_WEIGHT = optuna_helper.suggest_float("macro_illiq_interaction_weight", 0.0, 0.5) # Tunable weight for macro interaction on illiquidity momentum

    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        ret = panel["ret"].unstack("secid")  # Daily total returns for individual securities
        value = panel["value"].unstack("secid")  # Daily turnover in rubles
        usdrub = panel["usdrub"].unstack("secid") # USDRUB exchange rate
        brent = panel["brent"].unstack("secid") # Brent oil price index
        ruonia = panel["ruonia"].unstack("secid") # RUONIA rate

        # Calculate Amihud illiquidity: |return| per ruble of value.
        # Divide value by 1e6 to keep illiquidity values in a reasonable range (e.g., return per million rubles turnover).
        # Handle division by zero by using .where(value > 0) to avoid infinite values. (illiquidity_calculation_robustness)
        illiq_unscaled = ret.abs() / (value.where(value > 0) / 1e6)

        # Dynamically scale illiquidity by the inverse of its interquartile range (IQR).
        # This makes the illiquidity metric more comparable across different periods and securities.
        iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
        # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is.
        iqr = iqr.where(iqr != 0, 1e-6)
        
        # Clip the illiquidity scaling factor (1/iqr) to prevent extreme values from very small IQRs
        # This ensures stability in the illiquidity metric. (scaling_factor_tuning)
        scaling_factor = (1 / iqr).clip(upper=1/self.ILLIQ_MOM_SCALING_FACTOR_CLIP)
        illiq = illiq_unscaled * scaling_factor  # Scale illiquidity by 1/IQR for normalization

        # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
        # Both long and short terms now use DECAYLINEAR for consistent smoothing. (decay_linear_application)
        # Using tunable decay windows for both long and short terms.
        long_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_LONG_DECAY)
        short_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_SHORT_DECAY)
        illiq_mom = long_term_illiq_mean - short_term_illiq_mean

        # Calculate USDRUB daily returns for macro conditioning, using a lag defined in __init__.S
        usdrub_returns = DELTA(usdrub, self.USDRUB_LAG) / usdrub.shift(self.USDRUB_LAG)
        # Calculate a decay-weighted trend for USDRUB with a tunable window defined in __init__.S
        usdrub_trend = DECAYLINEAR(usdrub_returns, self.USDRUB_TREND_WINDOW).ffill().fillna(0)

        # Calculate Brent oil daily returns for macro conditioning, using a lag defined in __init__.S
        brent_returns = DELTA(brent, self.BRENT_LAG) / brent.shift(self.BRENT_LAG)
        # Calculate a decay-weighted trend for Brent with a tunable window defined in __init__.S
        brent_trend = DECAYLINEAR(brent_returns, self.BRENT_TREND_WINDOW).ffill().fillna(0)

        # Calculate RUONIA daily returns for macro conditioning, using a lag defined in __init__.S
        ruonia_returns = DELTA(ruonia, self.RUONIA_LAG) / ruonia.shift(self.RUONIA_LAG)
        # Calculate a decay-weighted trend for RUONIA with a tunable window defined in __init__.S
        ruonia_trend = DECAYLINEAR(ruonia_returns, self.RUONIA_TREND_WINDOW).ffill().fillna(0)

        # Introduce macro factor influence into illiquidity momentum (macro_conditioning, new_mechanism_exploration)
        # Z-score macro trends to normalize their impact.
        z_usdrub = ZSCORE(usdrub_trend)
        z_brent = ZSCORE(brent_trend)
        z_ruonia = ZSCORE(ruonia_trend) # Z-score RUONIA trend for inclusion in macro interaction

        # Conditional adjustment for illiquidity momentum based on macro trends.
        # The factor is scaled by an interaction term to reflect macro regime impact,
        # now including RUONIA trend as per [macro_factor_selection] insight.
        macro_adjusted_illiq_mom = illiq_mom * (1 + self.MACRO_ILLIQ_INTERACTION_WEIGHT * (z_usdrub + z_brent + z_ruonia) / 3)

        # Reverting `ZSCORE` before `RANK` to improve performance, as `ZSCORE` was found to degrade metrics previously. (normalization_strategy)
        return RANK(macro_adjusted_illiq_mom)

# The entrypoint function to instantiate the Factor class and call its entrypoint method
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)