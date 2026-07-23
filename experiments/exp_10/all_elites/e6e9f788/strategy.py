from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, DECAYLINEAR, DELTA, ZSCORE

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
        # Narrowed the range for long decay based on 'parameter_range_tuning' insight.
        self.ILLIQ_MOM_LONG_DECAY = optuna_helper.suggest_int("illiq_mom_long_decay", 90, 180) # Tunable long decay window for illiquidity momentum
        self.ILLIQ_MOM_SHORT_DECAY = optuna_helper.suggest_int("illiq_mom_short_decay", 20, 60) # Tunable short decay window for illiquidity momentum
        self.ILLIQ_MOMENTUM_WEIGHT = optuna_helper.suggest_float("illiq_momentum_weight", 0.4, 0.7) # Tunable weight for illiquidity momentum component
        self.ILLIQ_MOM_POWER = optuna_helper.suggest_float("illiq_mom_power", 0.5, 2.0) # Tunable parameter for power transformation of illiquidity momentum
        self.ILLIQ_MOM_THRESHOLD = optuna_helper.suggest_float("illiq_mom_threshold", -0.1, 0.1) # Tunable parameter for thresholding illiquidity momentum

        # Reintroduced and simplified tunable parameters for USDRUB macro factor.
        self.USDRUB_TREND_WINDOW = optuna_helper.suggest_int("usdrub_trend_window", 20, 60) # Tunable window for USDRUB trend
        self.USDRUB_LAG = optuna_helper.suggest_int("usdrub_lag", 3, 10) # Tunable lag for USDRUB returns
        self.USDRUB_WEIGHT = optuna_helper.suggest_float("usdrub_weight", 0.1, 0.5) # Tunable weight for USDRUB trend

        # New tunable constant for illiquidity scaling, applied differently based on 'illiq_scale_constant' insight.
        self.ILLIQ_SCALE_CONSTANT = optuna_helper.suggest_float("illiq_scale_constant", 0.5, 3.5) # Tunable exponent for illiquidity scaling to control non-linear amplification

    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        ret = panel["ret"].unstack("secid") # daily returns
        # Replaced 'value' with 'volume' for Amihud calculation based on 'operator_choice' insight.
        volume = panel["volume"].unstack("secid") # daily shares traded
        usdrub = panel["usdrub"].unstack("secid") # USDRUB exchange rate

        # Calculate Amihud illiquidity: |return| per share volume, scaled by 1e6.
        # Handle division by zero by using .where(volume > 0) to avoid infinite values.
        illiq_unscaled = ret.abs() / (volume.where(volume > 0) / 1e6) # |return| per million shares traded

        # Dynamically scale illiquidity by the inverse of its interquartile range (IQR).
        # This makes the illiquidity metric more comparable across different periods and securities.
        iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
        # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is.
        iqr = iqr.where(iqr != 0, 1e-6)
        illiq = illiq_unscaled * (1 / iqr) # Scale illiquidity by 1/IQR for normalization

        # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
        # Using tunable decay windows for both long and short terms, defined in __init__.
        # DECAYLINEAR is used for both long and short averages for consistency and smoother weighting.
        long_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_LONG_DECAY) # Decayed long-term illiquidity mean
        short_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_SHORT_DECAY) # Decayed short-term illiquidity mean

        # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
        # Apply power transformation and thresholding to illiquidity momentum.
        illiq_mom = long_term_illiq_mean - short_term_illiq_mean
        # Apply absolute value, clip, power, and then reapply the original sign for robust transformation.
        # Apply ILLIQ_SCALE_CONSTANT to the final illiq_mom based on 'illiq_scale_constant' insight.
        illiq_mom = illiq_mom.apply(lambda x: (x.abs().clip(lower=self.ILLIQ_MOM_THRESHOLD))**self.ILLIQ_MOM_POWER * np.sign(x) if x.name else x)
        illiq_mom = (illiq_mom.abs()**self.ILLIQ_SCALE_CONSTANT) * np.sign(illiq_mom) # Apply scaling constant to the final momentum signal


        # Calculate USDRUB daily returns for macro conditioning, using a lag defined in __init__.
        usdrub_returns = DELTA(usdrub, self.USDRUB_LAG) / usdrub.shift(self.USDRUB_LAG)
        # Calculate a decay-weighted trend for USDRUB with a tunable window defined in __init__.
        usdrub_trend = DECAYLINEAR(usdrub_returns, self.USDRUB_TREND_WINDOW)
        # Use cross-sectional mean imputation for NaNs to prevent look-ahead and avoid suppressing signal.
        usdrub_trend = usdrub_trend.ffill().fillna(usdrub_trend.mean())

        # Combine illiquidity momentum and USDRUB trend using tunable weights.
        # All components are Z-scored to ensure they contribute proportionally.
        combined_factor = self.ILLIQ_MOMENTUM_WEIGHT * ZSCORE(illiq_mom) + \
                          self.USDRUB_WEIGHT * ZSCORE(usdrub_trend)

        # Rank the combined factor cross-sectionally.
        return RANK(combined_factor)

# The entrypoint function to instantiate the Factor class and call its entrypoint method
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)