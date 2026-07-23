from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR, ZSCORE, LOG, DELTA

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
        # Tunable decay lengths for volume surge components.
        # These parameters allow the model to adapt the responsiveness of the volume surge signal.
        self.decay_short_vol_surge = optuna_helper.suggest_int("decay_short_vol_surge", 10, 30) # Tunable decay for short-term volume surge, expanded range
        self.decay_long_vol_surge = optuna_helper.suggest_int("decay_long_vol_surge", 60, 120) # Tunable decay for long-term volume surge, expanded range

        # Tunable window lengths for illiquidity momentum
        self.ILLIQ_MOM_LONG_WINDOW = optuna_helper.suggest_int("illiq_mom_long_window", 80, 180) # Tunable long window for illiquidity momentum, expanded range
        self.ILLIQ_MOM_SHORT_WINDOW = optuna_helper.suggest_int("illiq_mom_short_window", 15, 50) # Tunable short window for illiquidity momentum, expanded range
        
        # Fixed minimum Interquartile Range to prevent division by zero or extreme scaling. Was tunable, now fixed for stability.
        self.MIN_IQR = 1e-6 # Fixed MIN_IQR threshold for robustness.

        # Tunable Weights for Combined Factor
        # Introducing tunable weights for each z-scored component to optimize their contribution.
        self.VOL_SURGE_WEIGHT = optuna_helper.suggest_float("vol_surge_weight", 0.3, 2.0) # Tunable weight for volume surge component, expanded range
        self.ILLIQ_MOM_WEIGHT = optuna_helper.suggest_float("illiq_mom_weight", 0.3, 2.0) # Tunable weight for illiquidity momentum component, expanded range

        # Tunable window for calculating the USDRUB trend, slightly increased to smooth. (macro_conditioning_refinement)
        self.USDRUB_TREND_WINDOW = optuna_helper.suggest_int("usdrub_trend_window", 30, 60) # Tunable window for USDRUB trend
        self.USDRUB_LAG = optuna_helper.suggest_int("usdrub_lag", 3, 10) # Tunable lag for USDRUB returns
        self.USDRUB_WEIGHT = optuna_helper.suggest_float("usdrub_weight", 0.1, 1.0) # Tunable weight for USDRUB trend

        # Tunable window for Parkinson's volatility
        self.PARKINSON_VOL_WINDOW = optuna_helper.suggest_int("parkinson_vol_window", 10, 40) # Tunable window for smoothing Parkinson's volatility
        self.PARKINSON_VOL_WEIGHT = optuna_helper.suggest_float("parkinson_vol_weight", 0.1, 1.0) # Tunable weight for Parkinson's volatility

    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        # --- Volume Surge Component ---
        # Daily volume in shares
        vol = panel["volume"].unstack("secid")

        # Calculate volume surge using DECAYLINEAR: short-term decayed mean volume vs long-term decayed mean volume
        # This captures a burst of unusually high volume while allowing for adaptive decay.
        volume_surge = DECAYLINEAR(vol, self.decay_short_vol_surge) / DECAYLINEAR(vol, self.decay_long_vol_surge)
        # Z-score normalize the volume surge cross-sectionally to make it comparable
        volume_surge_zscore = ZSCORE(volume_surge).fillna(0)

        # --- Illiquidity Momentum Component ---
        # Daily total returns for individual securities
        ret = panel["ret"].unstack("secid")
        # Daily turnover in rubles
        value = panel["value"].unstack("secid")

        # Calculate Amihud illiquidity: |return| per ruble of volume
        # Handle division by zero by using .where(value > 0) to avoid infinite values.
        illiq_unscaled = ret.abs() / value.where(value > 0)

        # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
        # This makes the illiquidity metric more comparable across different periods and securities.
        iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
        # Ensure IQR is not zero or extremely small to prevent division by zero or excessive scaling.
        iqr = iqr.clip(lower=self.MIN_IQR) # Use fixed MIN_IQR for robustness
        illiq = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization

        # Calculate illiquidity momentum using DECAYLINEAR for smoother, adaptively weighted averages.
        # This replaces simple rolling means to align with other momentum components and improve responsiveness.
        long_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_LONG_WINDOW)
        short_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_SHORT_WINDOW)

        # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
        illiq_mom = long_term_illiq_mean - short_term_illiq_mean
        # Z-score normalize the illiquidity momentum cross-sectionally for blending.
        illiq_mom_zscore = ZSCORE(illiq_mom).fillna(0)

        # --- USDRUB Trend Component ---
        usdrub = panel["usdrub"].unstack("secid") # USD/RUB exchange rate as macro-factor
        # Calculate USDRUB daily returns for macro conditioning, using a tunable lag
        usdrub_returns = DELTA(usdrub, self.USDRUB_LAG) / usdrub.shift(self.USDRUB_LAG)
        # Calculate a decay-weighted trend for USDRUB with a tunable window
        usdrub_trend = DECAYLINEAR(usdrub_returns, self.USDRUB_TREND_WINDOW)
        # Z-score normalize the USDRUB trend
        zscored_usdrub_trend = ZSCORE(usdrub_trend).fillna(0)

        # --- Parkinson's Volatility Component ---
        high = panel["high"].unstack("secid") # daily high price
        low = panel["low"].unstack("secid") # daily low price
        # Calculate Parkinson's volatility as a path quality metric.
        # LOG(high/low) is a proxy for daily return range, smoothed using DECAYLINEAR.
        parkinson_volatility = DECAYLINEAR(LOG(high / low), self.PARKINSON_VOL_WINDOW)
        # Z-score normalize the Parkinson's volatility
        zscored_parkinson_volatility = ZSCORE(parkinson_volatility).fillna(0)

        # --- Combined Factor ---
        # Combine the normalized volume surge, illiquidity momentum, USDRUB trend, and Parkinson's volatility components.
        # This aims to create a more robust single factor by leveraging multiple distinct alpha sources.
        # Weights are now tunable to allow for optimization of their relative importance.
        combined_factor = (self.VOL_SURGE_WEIGHT * volume_surge_zscore) + \
                          (self.ILLIQ_MOM_WEIGHT * illiq_mom_zscore) + \
                          (self.USDRUB_WEIGHT * zscored_usdrub_trend) + \
                          (self.PARKINSON_VOL_WEIGHT * zscored_parkinson_volatility)

        # Rank the combined factor cross-sectionally to generate the final factor.
        # Higher ranks indicate a stronger combined signal.
        return RANK(combined_factor)

# The entrypoint function to instantiate the Factor class and call its entrypoint method
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)