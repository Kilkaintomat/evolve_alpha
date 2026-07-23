from __future__ import annotations

import pandas as pd
import optuna

from helper import RANK, DECAYLINEAR, DELTA, ZSCORE, TS_MEAN, CORR

class Factor:
    def __init__(self, trial: optuna.trial.Trial):
        # Tunable window lengths for illiquidity momentum and USDRUB trend and volume surge
        # These parameters are now exposed for optimization to improve signal responsiveness and stability.
        # Adjusted for smoother, more stable illiquidity momentum (window_length_optimization)
        self.ILLIQ_MOM_LONG_WINDOW = trial.suggest_int("illiq_mom_long_window", 120, 200)  # Tunable long window for illiquidity momentum
        self.ILLIQ_MOM_SHORT_WINDOW = trial.suggest_int("illiq_mom_short_window", 40, 80)  # Tunable short window for illiquidity momentum
        # Adjusted for smoother macro trend capture (macro_conditioning_refinement)
        self.USDRUB_TREND_WINDOW = trial.suggest_int("usdrub_trend_window", 30, 60) # Tunable window for calculating the USDRUB trend, slightly increased to smooth.
        self.USDRUB_LAG = trial.suggest_int("usdrub_lag", 3, 7) # Tunable lag for USDRUB returns to capture delayed impact

        # Tunable weights for the combined factor components. These replace rigid constants.
        self.USDRUB_CORR_WEIGHT = trial.suggest_float("usdrub_corr_weight", 0.1, 1.0) # Tunable weight for USDRUB trend in the combined factor, replacing fixed USDRUB_WEIGHT
        self.VOL_SURGE_CORR_WEIGHT = trial.suggest_float("vol_surge_corr_weight", 0.1, 1.0) # Tunable weight for volume surge in the combined factor, replacing fixed VOL_SURGE_WEIGHT

        # New tunable parameter for the correlation window to explore interaction between illiquidity and volume.
        self.CORR_WINDOW = trial.suggest_int("corr_window", 15, 30) # Tunable window for calculating rolling correlation between illiquidity momentum and volume surge


        self.VOL_SURGE_SHORT_WINDOW = trial.suggest_int("vol_surge_short_window", 15, 30) # Tunable short window for volume surge, to capture recent spikes
        self.VOL_SURGE_LONG_WINDOW = trial.suggest_int("vol_surge_long_window", 50, 80) # Tunable long window for volume surge, to establish a baseline

    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        ret = panel["ret"].unstack("secid")  # дневные доходности бумаг
        value = panel["value"].unstack("secid")  # дневной оборот в рублях
        usdrub = panel["usdrub"].unstack("secid") # курс доллар-рубль как макро-фактор

        # Calculate Amihud illiquidity: |return| per ruble of volume
        # Handle division by zero by using .where(value > 0) to avoid infinite values.
        illiq_unscaled = ret.abs() / value.where(value > 0)  # |доходность| на рубль оборота (защита от нулевого оборота)

        # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
        # This makes the illiquidity metric more comparable across different periods and securities.
        # This addresses the 'scaling_factor' insight by making the scaling adaptive instead of fixed.
        iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
        # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is.
        iqr = iqr.where(iqr != 0, 1e-6)
        illiq = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization

        # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
        # Using tunable windows for long and short terms.
        # This aims to capture trends in illiquidity rather than just its level.
        # DECAYLINEAR is used for both long and short averages for consistency and smoother weighting.
        long_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_LONG_WINDOW)  # Декайно-взвешенная средняя неликвидность за более долгий период
        short_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_SHORT_WINDOW)  # Декайно-взвешенная средняя неликвидность за короткий период

        # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
        # A positive value suggests illiquidity has increased over the long term relative to the short term.
        # This mechanism captures illiquidity trends, aiming for better predictive power.
        illiq_mom = long_term_illiq_mean - short_term_illiq_mean

        # Calculate USDRUB daily returns for macro conditioning, using a lag
        usdrub_returns = DELTA(usdrub, self.USDRUB_LAG) / usdrub.shift(self.USDRUB_LAG)
        # Calculate a simple moving average trend for USDRUB with a tunable window
        # This integrates a macro factor, addressing the 'macro_conditioning_refinement' insight.
        usdrub_trend = TS_MEAN(usdrub_returns, self.USDRUB_TREND_WINDOW) # Changed to TS_MEAN for a more stable trend

        # Calculate volume surge: short-term decaying average volume over long-term decaying average volume.
        # This captures abnormal volume activity, contributing to the 'new_mechanism_exploration' insight.
        # Using DECAYLINEAR for smoothing, consistent with 'decaylinear_consistency' insight.
        short_term_volume = DECAYLINEAR(value, self.VOL_SURGE_SHORT_WINDOW)
        long_term_volume = DECAYLINEAR(value, self.VOL_SURGE_LONG_WINDOW)
        volume_surge_ratio = short_term_volume / long_term_volume.where(long_term_volume != 0, 1e-6)

        # Calculate rolling correlation between Z-scored illiquidity momentum and volume surge ratio.
        # This explores a new interaction mechanism and dynamic weighting.
        # Fill NaNs with 0 temporarily for correlation calculation, as CORR expects no NaNs.
        corr_illiq_vol = CORR(ZSCORE(illiq_mom).fillna(0), ZSCORE(volume_surge_ratio).fillna(0), self.CORR_WINDOW)
        # Rank the correlation cross-sectionally to use it as a dynamic weight.
        # Higher correlation rank means these two factors are more aligned, potentially increasing their joint importance.
        ranked_corr = RANK(corr_illiq_vol)

        # Dynamically weight illiquidity momentum by the ranked correlation, then add volume surge ratio.
        # This creates a composite signal from illiquidity and volume, where their combined contribution is moderated by their recent correlation.
        # The overall contribution of this composite signal is then scaled by VOL_SURGE_CORR_WEIGHT.
        illiq_vol_composite = (ZSCORE(illiq_mom) + ZSCORE(volume_surge_ratio) * RANK(ranked_corr)).fillna(0)

        # Combine the dynamically weighted illiquidity-volume composite with the USDRUB trend using tunable weights
        # All components are Z-scored to ensure they contribute proportionally, addressing 'factor_combination_method'.
        # fillna(0) is used after Z-scoring as a robust way to handle NaNs, addressing 'fill_na_strategy'.
        combined_factor = illiq_vol_composite * self.VOL_SURGE_CORR_WEIGHT + \
                          self.USDRUB_CORR_WEIGHT * ZSCORE(usdrub_trend).fillna(0)

        # Rank the combined factor cross-sectionally. Higher rank implies stronger illiquidity increase,
        # positive USDRUB trend, and/or higher volume surge, which could be associated with future performance.
        return RANK(combined_factor)

# The entrypoint function to instantiate the Factor class and call its entrypoint method
def entrypoint(panel: pd.DataFrame, trial: optuna.trial.Trial | None = None) -> pd.DataFrame:
    # If trial is not provided (e.g., during backtesting), create a dummy for static execution.
    # In a real Optuna study, 'trial' would be provided by the Optuna framework.
    if trial is None:
        class DummyTrial:
            def suggest_int(self, name, low, high, step=1):
                return (low + high) // 2
            def suggest_float(self, name, low, high, step=None):
                return (low + high) / 2.0
        trial = DummyTrial() # type: ignore[assignment]

    return Factor(trial).entrypoint(panel)