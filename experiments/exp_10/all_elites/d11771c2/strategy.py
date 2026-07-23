from __future__ import annotations

import pandas as pd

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
        # These parameters are now exposed for optimization to improve signal responsiveness and stability.
        self.ILLIQ_MOM_LONG_WINDOW = optuna_helper.suggest_int("illiq_mom_long_window", 120, 200) # Tunable long window for illiquidity momentum, expanded range
        self.ILLIQ_MOM_SHORT_WINDOW = optuna_helper.suggest_int("illiq_mom_short_window", 30, 60) # Tunable short window for illiquidity momentum, expanded range
        self.ILLIQ_MOM_WEIGHT = optuna_helper.suggest_float("illiq_mom_weight", 0.5, 1.5) # Tunable weight for illiquidity momentum

        # Tunable window for calculating the USDRUB trend, slightly increased to smooth.
        self.USDRUB_TREND_WINDOW = optuna_helper.suggest_int("usdrub_trend_window", 30, 60) # Tunable window for USDRUB trend
        self.USDRUB_WEIGHT = optuna_helper.suggest_float("usdrub_weight", 0.2, 0.8) # Tunable weight for USDRUB trend

        # Tunable short and long windows for volume surge, to capture recent spikes and establish a baseline
        self.VOL_SURGE_SHORT_WINDOW = optuna_helper.suggest_int("vol_surge_short_window", 20, 40) # Tunable short window for volume surge
        self.VOL_SURGE_LONG_WINDOW = optuna_helper.suggest_int("vol_surge_long_window", 60, 90) # Tunable long window for volume surge
        self.VOL_SURGE_WEIGHT = optuna_helper.suggest_float("vol_surge_weight", 0.1, 0.5) # Tunable weight for volume surge

        # Tunable window for smoothing Parkinson's volatility
        self.PARKINSON_VOL_WINDOW = optuna_helper.suggest_int("parkinson_vol_window", 15, 30) # Tunable window for Parkinson's volatility
        self.PARKINSON_VOL_WEIGHT = optuna_helper.suggest_float("parkinson_vol_weight", 0.1, 0.4) # Tunable weight for Parkinson's volatility

        # Tunable window for close to vwap factor
        self.CLOSE_TO_VWAP_WINDOW = optuna_helper.suggest_int("close_to_vwap_window", 5, 20) # Tunable window for close_to_vwap
        self.CLOSE_TO_VWAP_WEIGHT = optuna_helper.suggest_float("close_to_vwap_weight", 0.1, 0.5) # Tunable weight for close_to_vwap

    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        ret = panel["ret"].unstack("secid")  # daily returns
        value = panel["value"].unstack("secid")  # daily turnover in rubles
        usdrub = panel["usdrub"].unstack("secid") # USD/RUB exchange rate as macro-factor
        high = panel["high"].unstack("secid") # daily high price
        low = panel["low"].unstack("secid") # daily low price
        close = panel["close"].unstack("secid") # raw close price
        vwap = panel["vwap"].unstack("secid") # volume-weighted average price

        # Calculate Amihud illiquidity: |return| per ruble of volume
        # Handle division by zero by using .where(value > 0) to avoid infinite values.
        illiq_unscaled = ret.abs() / value.where(value > 0)  # |return| per ruble of turnover (zero turnover protection)

        # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
        # This makes the illiquidity metric more comparable across different periods and securities.
        iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
        # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is.
        iqr = iqr.where(iqr != 0, 1e-6)
        illiq = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization

        # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
        # Using tunable windows for long and short terms.
        # This aims to capture trends in illiquidity rather than just its level.
        # DECAYLINEAR is used for both long and short averages for consistency and smoother weighting.
        long_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_LONG_WINDOW)
        short_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_SHORT_WINDOW)
        illiq_mom = long_term_illiq_mean - short_term_illiq_mean

        # Calculate USDRUB trend using DECAYLINEAR on log returns for smoothness.
        # This integrates a macro factor, addressing the 'macro_conditioning' insight.
        # Removed explicit lag and use log returns for a smoother trend.
        usdrub_trend = DECAYLINEAR(LOG(usdrub).pct_change(), self.USDRUB_TREND_WINDOW)

        # Calculate volume surge: short-term decaying average volume over long-term decaying average volume.
        # This captures abnormal volume activity.
        # Using DECAYLINEAR for smoothing.
        short_term_volume = DECAYLINEAR(value, self.VOL_SURGE_SHORT_WINDOW)
        long_term_volume = DECAYLINEAR(value, self.VOL_SURGE_LONG_WINDOW)
        volume_surge_ratio = short_term_volume / long_term_volume.where(long_term_volume != 0, 1e-6)

        # Calculate Parkinson's volatility as a path quality metric.
        # LOG(high/low) is a proxy for daily return range, smoothed using DECAYLINEAR.
        parkinson_volatility = DECAYLINEAR(LOG(high / low), self.PARKINSON_VOL_WINDOW)

        # Calculate close to vwap factor as a different market microstructure signal.
        # This captures potential buying/selling pressure based on where the close price lands relative to VWAP.
        close_to_vwap = DECAYLINEAR((close - vwap) / vwap, self.CLOSE_TO_VWAP_WINDOW)

        # Normalize all components using ZSCORE before combining.
        # This ensures each component contributes proportionally to the final factor.
        zscored_illiq_mom = ZSCORE(illiq_mom).fillna(0)
        zscored_usdrub_trend = ZSCORE(usdrub_trend).fillna(0)
        zscored_volume_surge_ratio = ZSCORE(volume_surge_ratio).fillna(0)
        zscored_parkinson_volatility = ZSCORE(parkinson_volatility).fillna(0)
        zscored_close_to_vwap = ZSCORE(close_to_vwap).fillna(0)

        # Combine factors using tunable weights for each z-scored component.
        # NaN values are filled with 0 after Z-scoring to avoid bias from ffill and ensure a neutral contribution.
        combined_factor = (
            self.ILLIQ_MOM_WEIGHT * zscored_illiq_mom +
            self.USDRUB_WEIGHT * zscored_usdrub_trend +
            self.VOL_SURGE_WEIGHT * zscored_volume_surge_ratio +
            self.PARKINSON_VOL_WEIGHT * zscored_parkinson_volatility +
            self.CLOSE_TO_VWAP_WEIGHT * zscored_close_to_vwap
        )

        # Rank the combined factor cross-sectionally. Higher rank implies stronger illiquidity increase,
        # positive USDRUB trend, higher volume surge, and/or higher Parkinson's volatility, which could
        # be associated with future performance.
        return RANK(combined_factor)

# The entrypoint function to instantiate the Factor class and call its entrypoint method
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)