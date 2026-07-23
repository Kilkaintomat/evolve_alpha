from __future__ import annotations

import pandas as pd

from helper import DECAYLINEAR, RANK, REGBETA, TS_MEAN, ZSCORE

# Placeholder for Optuna-like suggestion functions. In a real harness, these would come from Optuna.
class OptunaHelper:
    def suggest_int(self, name, low, high, step=1):
        # For static execution, return a default value within the range.
        return (low + high) // 2

    def suggest_float(self, name, low, high, step=None):
        # For static execution, return a default value within the range.
        return (low + high) / 2.0

    def suggest_categorical(self, name, choices):
        # For static execution, return the first choice.
        return choices[0]

# Instantiate the helper for parameter suggestions
optuna_helper = OptunaHelper()

class Factor:
    def __init__(self):
        # Tunable weights for combining the normalized components. Allowing the model to learn optimal contributions.
        # Addressing 'component_weighting' insight by making these tunable.
        self.VOLUME_SURGE_WEIGHT = optuna_helper.suggest_float("volume_surge_weight", 0.1, 0.5) # Tunable weight for volume surge
        self.RESIDUAL_MOMENTUM_WEIGHT = optuna_helper.suggest_float("residual_momentum_weight", 0.1, 0.5) # Tunable weight for residual momentum
        # Removed OVERNIGHT_MOMENTUM_WEIGHT as overnight momentum component was removed in the parent.
        self.ILLIQ_MOM_WEIGHT = optuna_helper.suggest_float("illiq_mom_weight", 0.1, 0.5) # Tunable weight for illiquidity momentum

        # Tunable window lengths for volume surge to better capture anomalies.
        # Addressing 'window_length_optimization' insight.
        self.VOL_SURGE_SHORT_WINDOW = optuna_helper.suggest_int("vol_surge_short_window", 5, 20) # Short window for volume surge
        self.VOL_SURGE_LONG_WINDOW = optuna_helper.suggest_int("vol_surge_long_window", 40, 80) # Long window for volume surge

        # Tunable window lengths for illiquidity momentum.
        # Addressing 'window_length_optimization' insight.
        self.ILLIQ_MOM_LONG_WINDOW = optuna_helper.suggest_int("illiq_mom_long_window", 100, 150) # Long window for illiquidity momentum
        self.ILLIQ_MOM_SHORT_WINDOW = optuna_helper.suggest_int("illiq_mom_short_window", 50, 70) # Short window for illiquidity momentum

        # Tunable normalization methods for each component, addressing the 'normalization_method' insight.
        self.VOLUME_SURGE_NORM_METHOD = optuna_helper.suggest_categorical("volume_surge_norm_method", ['RANK', 'ZSCORE'])
        self.RESIDUAL_MOMENTUM_NORM_METHOD = optuna_helper.suggest_categorical("residual_momentum_norm_method", ['RANK', 'ZSCORE'])
        self.ILLIQ_MOM_NORM_METHOD = optuna_helper.suggest_categorical("illiq_mom_norm_method", ['RANK', 'ZSCORE'])

    def _normalize_factor(self, factor_series: pd.DataFrame, method: str) -> pd.DataFrame:
        # Helper to apply chosen normalization method
        if method == 'RANK':
            return RANK(factor_series)
        elif method == 'ZSCORE':
            return ZSCORE(factor_series)
        return factor_series # Should not happen with categorical choice

    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        # --- Volume Surge Component ---
        vol = panel["volume"].unstack("secid") # Daily volume in shares
        # Calculate volume surge: short-term mean volume vs long-term mean volume
        # Using tunable window lengths defined in __init__.
        volume_surge = TS_MEAN(vol, self.VOL_SURGE_SHORT_WINDOW) / TS_MEAN(vol, self.VOL_SURGE_LONG_WINDOW)
        # Normalize volume surge using the tunable method.
        volume_surge_factor = self._normalize_factor(volume_surge, self.VOLUME_SURGE_NORM_METHOD)

        # --- Residual Momentum Component ---
        ret = panel["ret"].unstack("secid") # Daily total returns for individual securities
        mkt = panel["mkt_ret"].groupby(level="begin").first() # Daily return of IMOEX

        # Calculate beta with an adjusted 60-bar window.
        beta = REGBETA(ret, mkt, 60)

        # Calculate residuals: security return minus market return adjusted by lagged beta.
        resid = ret.sub(beta.shift(1).mul(mkt, axis=0))

        # Calculate momentum using DECAYLINEAR of residuals.
        long_decay_resid = DECAYLINEAR(resid, 60)
        short_decay_resid = DECAYLINEAR(resid, 20)

        # The residual momentum is a ratio of slow and fast smoothed residual components.
        residual_momentum = long_decay_resid / short_decay_resid.where(short_decay_resid != 0, 1e-6)
        # Normalize residual momentum using the tunable method.
        residual_momentum_factor = self._normalize_factor(residual_momentum, self.RESIDUAL_MOMENTUM_NORM_METHOD)

        # --- Illiquidity Momentum Component ---
        ret = panel["ret"].unstack("secid") # Daily total returns for individual securities
        value = panel["value"].unstack("secid") # Daily turnover in rubles

        # Calculate Amihud illiquidity: |return| per ruble of volume
        illiq_unscaled = ret.abs() / value.where(value > 0)

        # Dynamically scale illiquidity by the inverse of its interquartile range (IQR).
        iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
        iqr = iqr.where(iqr != 0, 1e-6)
        illiq = illiq_unscaled * (1 / iqr) # Scale illiquidity by 1/IQR for normalization

        # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
        # Using tunable window lengths defined in __init__.
        long_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_LONG_WINDOW)
        short_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_SHORT_WINDOW)

        illiq_mom = long_term_illiq_mean - short_term_illiq_mean
        # Normalize illiquidity momentum using the tunable method.
        illiq_mom_factor = self._normalize_factor(illiq_mom, self.ILLIQ_MOM_NORM_METHOD)

        # --- Combined Factor ---
        # Collect all factors and their corresponding weights for blending.
        factors_to_blend = [
            volume_surge_factor,
            residual_momentum_factor,
            illiq_mom_factor # Removed overnight_momentum_factor as it was removed in the parent.
        ]
        # Using tunable weights for combining the normalized components.
        weights = [
            self.VOLUME_SURGE_WEIGHT,
            self.RESIDUAL_MOMENTUM_WEIGHT,
            self.ILLIQ_MOM_WEIGHT
        ]

        # Helper function to blend multiple factors with given weights and normalize.
        def alpha_blend(factors_list: list[pd.DataFrame], weights_list: list[float]) -> pd.DataFrame:
            if not factors_list or sum(weights_list) == 0:
                return pd.DataFrame() # Return empty if no factors or zero total weight

            # Z-score normalize each factor cross-sectionally for blending (already normalized by _normalize_factor)
            # We assume factors_list already contains normalized factors based on self.XXX_NORM_METHOD
            
            # Apply weights and sum them up
            weighted_sum = sum(f * w for f, w in zip(factors_list, weights_list))
            
            # Rank the final combined factor for the final alpha
            return RANK(weighted_sum)

        combined_factor = alpha_blend(factors_to_blend, weights)

        return combined_factor

# The entrypoint function to instantiate the Factor class and call its entrypoint method
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)