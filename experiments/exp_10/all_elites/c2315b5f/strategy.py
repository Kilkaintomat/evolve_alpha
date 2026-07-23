from __future__ import annotations

import pandas as pd
import numpy as np

from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, DELTA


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
        self.VOLUME_SURGE_WEIGHT = optuna_helper.suggest_float("volume_surge_weight", 0.1, 0.5) # Tunable weight for volume surge component
        self.RESIDUAL_MOMENTUM_WEIGHT = optuna_helper.suggest_float("residual_momentum_weight", 0.1, 0.5) # Tunable weight for residual momentum component
        self.OVERNIGHT_MOMENTUM_WEIGHT = optuna_helper.suggest_float("overnight_mom_weight", 0.1, 0.4) # Tunable weight for overnight momentum component
        self.ILLIQ_MOM_WEIGHT = optuna_helper.suggest_float("illiq_mom_weight", 0.1, 0.4) # Tunable weight for illiquidity momentum component
        self.OVERNIGHT_REVERSAL_WEIGHT = optuna_helper.suggest_float("overnight_reversal_weight", 0.05, 0.3) # Tunable weight for overnight reversal component
        self.USDRUB_WEIGHT = optuna_helper.suggest_float("usdrub_weight", 0.05, 0.3) # Tunable weight for USDRUB trend component (from Parent 2 influence)
        self.BRENT_WEIGHT = optuna_helper.suggest_float("brent_weight", 0.05, 0.3) # Tunable weight for Brent trend component (from Parent 2 influence)
        self.RUONIA_WEIGHT = optuna_helper.suggest_float("ruonia_weight", 0.02, 0.2) # Tunable weight for RUONIA trend component (from Parent 2 influence)
        self.MACRO_INTERACTION_WEIGHT = optuna_helper.suggest_float("macro_interaction_weight", 0.05, 0.3) # Tunable weight for macro interaction (from Parent 2 influence)

        # Tunable window lengths for volume surge. (From Parent 1)
        self.VOL_SURGE_SHORT_WINDOW = optuna_helper.suggest_int("vol_surge_short_window", 10, 30) # Tunable short window for volume surge
        self.VOL_SURGE_LONG_WINDOW = optuna_helper.suggest_int("vol_surge_long_window", 50, 100) # Tunable long window for volume surge

        # Tunable window length for beta calculation. (From Parent 1)
        self.BETA_WINDOW = optuna_helper.suggest_int("beta_window", 40, 80) # Tunable window for beta calculation

        # Tunable window lengths for residual momentum. (From Parent 1)
        self.RESID_MOM_LONG_WINDOW = optuna_helper.suggest_int("resid_mom_long_window", 50, 80) # Tunable long window for residual momentum
        self.RESID_MOM_SHORT_WINDOW = optuna_helper.suggest_int("resid_mom_short_window", 15, 30) # Tunable short window for residual momentum

        # Tunable window length for overnight momentum. (From Parent 1)
        self.OVERNIGHT_MOM_WINDOW = optuna_helper.suggest_int("overnight_mom_window", 15, 40) # Tunable window for overnight momentum
        
        # Tunable window lengths for illiquidity momentum. (From Parent 2, with ranges from Parent 1)
        self.ILLIQ_MOM_LONG_DECAY = optuna_helper.suggest_int("illiq_mom_long_decay", 90, 150) # Tunable long-term decay window for illiquidity momentum
        self.ILLIQ_MOM_SHORT_DECAY = optuna_helper.suggest_int("illiq_mom_short_decay", 20, 40) # Tunable short-term decay window for illiquidity momentum

        # Tunable clipping for the illiquidity scaling factor. (Modified from Parent 1, now tunable)
        # This makes the clipping threshold for illiquidity more adaptive to market conditions.
        self.ILLIQ_MOM_SCALING_FACTOR_CLIP = optuna_helper.suggest_float("illiq_mom_scaling_factor_clip", 1e-6, 1e-4) # Tunable clip for illiquidity scaling factor
        self.ILLIQ_SCALE_CONSTANT = optuna_helper.suggest_float("illiq_scale_constant", 0.1, 3.5) # Tunable exponent for illiquidity scaling (from Parent 2)
        self.ILLIQ_MOM_POWER = optuna_helper.suggest_float("illiq_mom_power", 1.0, 1.8) # Tunable parameter for power transformation of illiquidity momentum (from Parent 2)
        self.ILLIQ_MOM_THRESHOLD = optuna_helper.suggest_float("illiq_mom_threshold", -0.1, 0.1) # Tunable parameter for thresholding illiquidity momentum (from Parent 2)

        # Tunable parameter for additional illiquidity scaling (newly introduced).
        self.ILLIQ_ADDITIONAL_SCALING_FACTOR = optuna_helper.suggest_float("illiq_additional_scaling_factor", 0.5, 2.0) # Tunable factor for additional quantile-based scaling

        # Tunable parameters for macro factors (from Parent 2)
        self.USDRUB_TREND_WINDOW = optuna_helper.suggest_int("usdrub_trend_window", 20, 40) # Tunable window for USDRUB trend
        self.USDRUB_LAG = optuna_helper.suggest_int("usdrub_lag", 3, 10) # Tunable lag for USDRUB returns
        self.BRENT_TREND_WINDOW = optuna_helper.suggest_int("brent_trend_window", 20, 40) # Tunable window for Brent oil trend
        self.BRENT_LAG = optuna_helper.suggest_int("brent_lag", 3, 7) # Tunable lag for Brent oil returns
        self.RUONIA_TREND_WINDOW = optuna_helper.suggest_int("ruonia_trend_window", 20, 40) # Tunable window for RUONIA trend
        self.RUONIA_LAG = optuna_helper.suggest_int("ruonia_lag", 1, 5) # Tunable lag for RUONIA returns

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

        # Additional quantile-based scaling for illiquidity to enhance robustness
        # This provides a secondary normalization based on a wider percentile range, consistent with beneficial scaling patterns.
        percentile_diff = illiq.quantile(0.90) - illiq.quantile(0.10)
        # Ensure percentile_diff is not zero to prevent division by zero, use a small epsilon if it is.
        percentile_diff = percentile_diff.where(percentile_diff != 0, 1e-6)
        illiq = illiq * (self.ILLIQ_ADDITIONAL_SCALING_FACTOR / percentile_diff) # Apply tunable additional scaling factor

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
        macro_interaction_term = ZSCORE(usdrub_trend) * ZSCORE(brent_trend)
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