from __future__ import annotations

import pandas as pd
import numpy as np
import random

from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, DELTA


# Placeholder for Optuna-like suggestion functions. In a real harness, these would come from Optuna.
class OptunaHelper:
    def suggest_int(self, name, low, high, step=1):
        # For static execution, return a random value within the range for broader exploration.
        return random.randint(low, high)

    def suggest_float(self, name, low, high, step=None):
        # For static execution, return a random value within the range for broader exploration.
        return random.uniform(low, high)


# Instantiate the helper for parameter suggestions
optuna_helper = OptunaHelper()

def alpha_blend(factors: list[pd.DataFrame], weights: list[float]) -> pd.DataFrame:
    # Helper function to blend multiple factors with given weights and normalize.
    # First Z-score each factor, then apply weights, sum, and finally rank the combination.
    # This function is reintroduced from Parent 1 to leverage its structured multi-factor approach.
    if not factors or sum(weights) == 0:
        return pd.DataFrame() # Return empty if no factors or zero total weight
    
    # Z-score normalize each factor cross-sectionally to ensure comparable scales.
    normalized_factors = [ZSCORE(f) for f in factors]
    
    # Apply weights and sum them up to create a combined signal.
    weighted_sum = sum(nf * w for nf, w in zip(normalized_factors, weights))
    
    # Rank the final combined factor to produce a cross-sectional alpha.
    return RANK(weighted_sum)

class Factor:
    def __init__(self):
        # Tunable weights for combining the normalized components. (From Parent 1)
        # Reintroduced to capture diverse market anomalies effectively.
        # Expanded upper bound for weights to allow for stronger component contributions, addressing 'weight_distribution_optimization' insight.
        self.VOLUME_SURGE_WEIGHT = optuna_helper.suggest_float("volume_surge_weight", 0.1, 1.0)
        self.RESIDUAL_MOMENTUM_WEIGHT = optuna_helper.suggest_float("residual_momentum_weight", 0.1, 1.0)
        self.OVERNIGHT_MOMENTUM_WEIGHT = optuna_helper.suggest_float("overnight_mom_weight", 0.1, 1.0)
        self.ILLIQ_MOM_WEIGHT = optuna_helper.suggest_float("illiq_mom_weight", 0.1, 1.0)
        self.OVERNIGHT_REVERSAL_WEIGHT = optuna_helper.suggest_float("overnight_reversal_weight", 0.05, 1.0)
        self.USDRUB_WEIGHT = optuna_helper.suggest_float("usdrub_weight", 0.05, 1.0)
        self.BRENT_WEIGHT = optuna_helper.suggest_float("brent_weight", 0.05, 1.0)
        self.RUONIA_WEIGHT = optuna_helper.suggest_float("ruonia_weight", 0.02, 1.0)
        self.MACRO_INTERACTION_WEIGHT = optuna_helper.suggest_float("macro_interaction_weight", 0.05, 1.0)

        # Tunable window lengths for volume surge. (From Parent 1)
        self.VOL_SURGE_SHORT_WINDOW = optuna_helper.suggest_int("vol_surge_short_window", 10, 30)
        self.VOL_SURGE_LONG_WINDOW = optuna_helper.suggest_int("vol_surge_long_window", 50, 100)

        # Tunable window length for beta calculation. (From Parent 1)
        self.BETA_WINDOW = optuna_helper.suggest_int("beta_window", 40, 80)

        # Tunable window lengths for residual momentum. (From Parent 1)
        self.RESID_MOM_LONG_WINDOW = optuna_helper.suggest_int("resid_mom_long_window", 50, 80)
        self.RESID_MOM_SHORT_WINDOW = optuna_helper.suggest_int("resid_mom_short_window", 15, 30)

        # Tunable window length for overnight momentum. (From Parent 1)
        self.OVERNIGHT_MOM_WINDOW = optuna_helper.suggest_int("overnight_mom_window", 15, 40)
        
        # Tunable window lengths for illiquidity momentum. (From Parent 2, with ranges from Parent 1)
        self.ILLIQ_MOM_LONG_DECAY = optuna_helper.suggest_int("illiq_mom_long_decay", 90, 150)
        self.ILLIQ_MOM_SHORT_DECAY = optuna_helper.suggest_int("illiq_mom_short_decay", 20, 40)

        # Tunable clipping for the illiquidity scaling factor. (Modified from Parent 1, now tunable)
        # This makes the clipping threshold for illiquidity more adaptive to market conditions.
        # Expanded range for `ILLIQ_MOM_SCALING_FACTOR_CLIP` and `ILLIQ_SCALE_CONSTANT` for broader exploration, addressing 'illiquidity_scaling_mechanism' insight.
        self.ILLIQ_MOM_SCALING_FACTOR_CLIP = optuna_helper.suggest_float("illiq_mom_scaling_factor_clip", 1e-6, 1e-3)
        self.ILLIQ_SCALE_CONSTANT = optuna_helper.suggest_float("illiq_scale_constant", 0.1, 5.0)
        self.ILLIQ_MOM_POWER = optuna_helper.suggest_float("illiq_mom_power", 1.0, 1.8)
        self.ILLIQ_MOM_THRESHOLD = optuna_helper.suggest_float("illiq_mom_threshold", -0.1, 0.1)

        # Tunable parameters for macro factors (from Parent 2)
        self.USDRUB_TREND_WINDOW = optuna_helper.suggest_int("usdrub_trend_window", 20, 40)
        self.USDRUB_LAG = optuna_helper.suggest_int("usdrub_lag", 3, 10)
        self.BRENT_TREND_WINDOW = optuna_helper.suggest_int("brent_trend_window", 20, 40)
        self.BRENT_LAG = optuna_helper.suggest_int("brent_lag", 3, 7)
        self.RUONIA_TREND_WINDOW = optuna_helper.suggest_int("ruonia_trend_window", 20, 40)
        self.RUONIA_LAG = optuna_helper.suggest_int("ruonia_lag", 1, 5)
        # New tunable parameter for different macro interaction types, addressing 'feature_engineering_exploration' insight.
        self.MACRO_INTERACTION_TYPE = optuna_helper.suggest_int("macro_interaction_type", 0, 1)

    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        # --- Data Preparation ---
        # Unstacking necessary data for calculations.
        ret = panel["ret"].unstack("secid")
        open_prices = panel["open"].unstack("secid")
        adj_close = panel["adj_close"].unstack("secid")
        volume = panel["volume"].unstack("secid")
        value = panel["value"].unstack("secid") # Using value for illiquidity as per Parent 2
        mkt = panel["mkt_ret"].groupby(level="begin").first()
        usdrub = panel["usdrub"].unstack("secid")
        brent = panel["brent"].unstack("secid")
        ruonia = panel["ruonia"].unstack("secid")

        # --- Volume Surge Component (from Parent 1) ---
        # Calculates short-term volume compared to long-term volume to detect unusual activity.
        volume_surge = DECAYLINEAR(volume, self.VOL_SURGE_SHORT_WINDOW) / DECAYLINEAR(volume, self.VOL_SURGE_LONG_WINDOW)
        # Rank normalize the volume surge cross-sectionally for blending.
        volume_surge_factor = RANK(volume_surge)

        # --- Residual Momentum Component (from Parent 1) ---
        # Calculates security returns adjusted for market beta, then smooths these residuals.
        beta = REGBETA(ret, mkt, self.BETA_WINDOW)
        # Lag beta to prevent look-ahead bias and multiply by market return to get beta-adjusted market component.
        resid = ret.sub(beta.shift(1).mul(mkt, axis=0))
        # Apply DECAYLINEAR for robust momentum calculation over different windows.
        long_decay_resid = DECAYLINEAR(resid, self.RESID_MOM_LONG_WINDOW)
        short_decay_resid = DECAYLINEAR(resid, self.RESID_MOM_SHORT_WINDOW)
        # Residual momentum as a ratio of slow and fast components, with a safeguard for division by zero.
        residual_momentum = long_decay_resid / short_decay_resid.where(short_decay_resid != 0, 1e-6)
        # Z-score normalize for blending.
        residual_momentum_factor = ZSCORE(residual_momentum)

        # --- Overnight Momentum Component (from Parent 1) ---
        # Captures momentum from overnight price changes.
        adj_close_shifted = adj_close.shift(1)
        overnight_ret = open_prices.div(adj_close_shifted) - 1
        # Smooths overnight returns using DECAYLINEAR.
        overnight_momentum = DECAYLINEAR(overnight_ret, self.OVERNIGHT_MOM_WINDOW)
        # Rank normalize for blending.
        overnight_momentum_factor = RANK(overnight_momentum)

        # --- Overnight Reversal Component (from Parent 1) ---
        # Captures short-term reversal patterns from overnight movements.
        overnight_reversal = overnight_ret * -1 # Reversal is typically the inverse of momentum.
        # Rank normalize for blending.
        overnight_reversal_factor = RANK(overnight_reversal)

        # --- Illiquidity Momentum Component (from Parent 2, integrated with Parent 1's blending) ---
        # Calculates Amihud illiquidity based on absolute return per ruble of turnover.
        illiq_unscaled = ret.abs() / value.where(value > 0, 1e-6) # Guard against division by zero.
        # Dynamically scale illiquidity by inverse IQR and apply tunable power for non-linear effects.
        iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
        iqr = iqr.where(iqr != 0, 1e-6)
        # Clip the scaling factor to prevent extreme values, then apply the tunable power.
        scaling_factor = (1 / iqr).clip(upper=1/self.ILLIQ_MOM_SCALING_FACTOR_CLIP)
        illiq = (illiq_unscaled * scaling_factor)**self.ILLIQ_SCALE_CONSTANT

        # Calculate illiquidity momentum as the difference between long and short-term decayed averages.
        long_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_LONG_DECAY)
        short_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_SHORT_DECAY)
        illiq_mom = long_term_illiq_mean - short_term_illiq_mean
        # Apply power transformation and thresholding to illiquidity momentum for robustness.
        illiq_mom = (illiq_mom.abs().clip(lower=self.ILLIQ_MOM_THRESHOLD))**self.ILLIQ_MOM_POWER * illiq_mom.apply(np.sign)

        # Rank normalize for blending.
        illiq_mom_factor = RANK(illiq_mom)

        # --- Macro Factors (from Parent 2, integrated with Parent 1's blending) ---
        # USDRUB Trend:
        usdrub_returns = DELTA(usdrub, self.USDRUB_LAG) / usdrub.shift(self.USDRUB_LAG)
        usdrub_trend = DECAYLINEAR(usdrub_returns, self.USDRUB_TREND_WINDOW).ffill().fillna(0)
        usdrub_trend_factor = ZSCORE(usdrub_trend)

        # Brent Trend:
        brent_returns = DELTA(brent, self.BRENT_LAG) / brent.shift(self.BRENT_LAG)
        brent_trend = DECAYLINEAR(brent_returns, self.BRENT_TREND_WINDOW).ffill().fillna(0)
        brent_trend_factor = ZSCORE(brent_trend)

        # RUONIA Trend:
        ruonia_returns = DELTA(ruonia, self.RUONIA_LAG) / ruonia.shift(self.RUONIA_LAG)
        ruonia_trend = DECAYLINEAR(ruonia_returns, self.RUONIA_TREND_WINDOW).ffill().fillna(0)
        ruonia_trend_factor = ZSCORE(ruonia_trend)

        # Macro Interaction Term (from Parent 2):
        # Use MACRO_INTERACTION_TYPE to switch between different interaction terms, addressing 'feature_engineering_exploration' insight.
        if self.MACRO_INTERACTION_TYPE == 0:
            macro_interaction_term = ZSCORE(usdrub_trend) * ZSCORE(brent_trend)
        else:
            macro_interaction_term = ZSCORE(ruonia_trend) * ZSCORE(brent_trend)
        macro_interaction_factor = ZSCORE(macro_interaction_term)

        # --- Combined Factor --- (Using alpha_blend from Parent 1)
        # Collect all factors and their corresponding weights for alpha_blend.
        factors_to_blend = [
            volume_surge_factor,
            residual_momentum_factor,
            overnight_momentum_factor,
            illiq_mom_factor,
            overnight_reversal_factor,
            usdrub_trend_factor,
            brent_trend_factor,
            ruonia_trend_factor,
            macro_interaction_factor
        ]
        # Using tunable weights for combining the normalized components.
        # Weights have expanded upper bounds as per 'weight_distribution_optimization' insight.
        weights = [
            self.VOLUME_SURGE_WEIGHT,
            self.RESIDUAL_MOMENTUM_WEIGHT,
            self.OVERNIGHT_MOMENTUM_WEIGHT,
            self.ILLIQ_MOM_WEIGHT,
            self.OVERNIGHT_REVERSAL_WEIGHT,
            self.USDRUB_WEIGHT,
            self.BRENT_WEIGHT,
            self.RUONIA_WEIGHT,
            self.MACRO_INTERACTION_WEIGHT
        ]

        # Use the alpha_blend helper function to combine and normalize factors.
        combined_factor = alpha_blend(factors_to_blend, weights)

        return combined_factor

# The entrypoint function to instantiate the Factor class and call its entrypoint method
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)