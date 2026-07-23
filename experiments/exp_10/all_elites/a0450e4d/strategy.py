from __future__ import annotations

import pandas as pd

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
        # Tunable window lengths for illiquidity momentum and USDRUB trend and volume surge
        # These parameters are now exposed for optimization to improve signal responsiveness and stability.
        # Expanded range for ILLIQ_MOM_LONG_WINDOW to allow for a wider search of long-term effects.
        self.ILLIQ_MOM_LONG_WINDOW = optuna_helper.suggest_int("illiq_mom_long_window", 80, 240) # Tunable long window for illiquidity momentum
        self.ILLIQ_MOM_SHORT_WINDOW = optuna_helper.suggest_int("illiq_mom_short_window", 30, 60) # Tunable short window for illiquidity momentum
        self.USDRUB_TREND_WINDOW = optuna_helper.suggest_int("usdrub_trend_window", 20, 40) # Tunable window for calculating the USDRUB trend
        # Expanded range for USDRUB_LAG to explore broader delayed macro impacts.
        self.USDRUB_LAG = optuna_helper.suggest_int("usdrub_lag", 2, 10) # Tunable lag for USDRUB returns to capture delayed impact
        self.USDRUB_WEIGHT = optuna_helper.suggest_float("usdrub_weight", 0.3, 0.7) # Tunable weight for USDRUB trend in the combined factor
        self.VOL_SURGE_SHORT_WINDOW = optuna_helper.suggest_int("vol_surge_short_window", 15, 25) # Tunable short window for volume surge, to capture recent spikes
        self.VOL_SURGE_LONG_WINDOW = optuna_helper.suggest_int("vol_surge_long_window", 50, 70) # Tunable long window for volume surge, to establish a baseline
        self.VOL_SURGE_WEIGHT = optuna_helper.suggest_float("vol_surge_weight", 0.1, 0.3) # Tunable weight for volume surge in the combined factor
        # New tunable parameters for Brent oil price factor.
        self.BRENT_TREND_WINDOW = optuna_helper.suggest_int("brent_trend_window", 20, 60) # Tunable window for Brent trend
        self.BRENT_WEIGHT = optuna_helper.suggest_float("brent_weight", 0.1, 0.5) # Tunable weight for Brent in combined factor

    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        ret = panel["ret"].unstack("secid")  # дневные доходности бумаг
        value = panel["value"].unstack("secid")  # дневной оборот в рублях
        usdrub = panel["usdrub"].unstack("secid") # курс доллар-рубль как макро-фактор
        brent = panel["brent"].unstack("secid") # Brent oil price as a new macro factor

        # Calculate Amihud illiquidity: |return| per ruble of volume
        # Handle division by zero by using .where(value > 0) to avoid infinite values.
        illiq_unscaled = ret.abs() / value.where(value > 0)  # |доходность| на рубль оборота (защита от нулевого оборота)

        # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
        # This makes the illiquidity metric more comparable across different periods and securities.
        # This addresses the 'adaptive_scaling_success' insight.
        iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
        # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is.
        iqr = iqr.where(iqr != 0, 1e-6)
        illiq = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization

        # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
        # Using tunable windows for long and short terms, defined in __init__.
        # DECAYLINEAR is used for both long and short averages for consistency and smoother weighting.
        long_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_LONG_WINDOW)  # Декайно-взвешенная средняя неликвидность за более долгий период
        short_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_SHORT_WINDOW)  # Декайно-взвешенная средняя неликвидность за короткий период

        # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
        illiq_mom = long_term_illiq_mean - short_term_illiq_mean

        # Calculate USDRUB daily returns for macro conditioning, using a lag defined in __init__.
        usdrub_returns = DELTA(usdrub, self.USDRUB_LAG) / usdrub.shift(self.USDRUB_LAG)
        # Calculate a decay-weighted trend for USDRUB with a tunable window defined in __init__.
        usdrub_trend = DECAYLINEAR(usdrub_returns, self.USDRUB_TREND_WINDOW)

        # Calculate Brent daily returns and trend for new macro conditioning.
        brent_returns = DELTA(brent, 1) / brent.shift(1)
        # Calculate a decay-weighted trend for Brent with a tunable window.
        brent_trend = DECAYLINEAR(brent_returns, self.BRENT_TREND_WINDOW)

        # Calculate volume surge: short-term decaying average volume over long-term decaying average volume.
        # Tunable windows defined in __init__.
        short_term_volume = DECAYLINEAR(value, self.VOL_SURGE_SHORT_WINDOW)
        long_term_volume = DECAYLINEAR(value, self.VOL_SURGE_LONG_WINDOW)
        volume_surge_ratio = short_term_volume / long_term_volume.where(long_term_volume != 0, 1e-6)

        # Combine illiquidity momentum, USDRUB trend, Brent trend, and volume surge using tunable weights.
        # All components are Z-scored to ensure they contribute proportionally.
        # ffill().fillna(0) is used as a robust way to handle NaNs, especially for macro factors which are constant across securities.
        combined_factor = ZSCORE(illiq_mom) + \
                          self.USDRUB_WEIGHT * ZSCORE(usdrub_trend.ffill().fillna(0)) + \
                          self.VOL_SURGE_WEIGHT * ZSCORE(volume_surge_ratio.ffill().fillna(0)) + \
                          self.BRENT_WEIGHT * ZSCORE(brent_trend.ffill().fillna(0))

        # Rank the combined factor cross-sectionally.
        return RANK(combined_factor)

# The entrypoint function to instantiate the Factor class and call its entrypoint method
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)