from __future__ import annotations

import pandas as pd

from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE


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
    if not factors or sum(weights) == 0:
        return pd.DataFrame() # Return empty if no factors or zero total weight
    
    # Z-score normalize each factor cross-sectionally
    normalized_factors = [ZSCORE(f) for f in factors]
    
    # Apply weights and sum them up
    weighted_sum = sum(nf * w for nf, w in zip(normalized_factors, weights))
    
    # Rank the final combined factor
    return RANK(weighted_sum)

class Factor:
    def __init__(self):
        # Tunable weights for combining the normalized components.
        # Reintroduced from a higher-performing parent to capture diverse market anomalies.
        self.VOLUME_SURGE_WEIGHT = optuna_helper.suggest_float("volume_surge_weight", 0.1, 0.5) # Tunable weight for volume surge component
        self.RESIDUAL_MOMENTUM_WEIGHT = optuna_helper.suggest_float("residual_momentum_weight", 0.1, 0.5) # Tunable weight for residual momentum component
        self.OVERNIGHT_MOMENTUM_WEIGHT = optuna_helper.suggest_float("overnight_mom_weight", 0.1, 0.4) # Tunable weight for overnight momentum component
        self.ILLIQ_MOM_WEIGHT = optuna_helper.suggest_float("illiq_mom_weight", 0.1, 0.4) # Tunable weight for illiquidity momentum component
        self.OVERNIGHT_REVERSAL_WEIGHT = optuna_helper.suggest_float("overnight_reversal_weight", 0.05, 0.3) # Tunable weight for overnight reversal component

        # Tunable window lengths for volume surge.
        self.VOL_SURGE_SHORT_WINDOW = optuna_helper.suggest_int("vol_surge_short_window", 10, 30) # Tunable short window for volume surge
        self.VOL_SURGE_LONG_WINDOW = optuna_helper.suggest_int("vol_surge_long_window", 50, 100) # Tunable long window for volume surge

        # Tunable window length for beta calculation.
        self.BETA_WINDOW = optuna_helper.suggest_int("beta_window", 40, 80) # Tunable window for beta calculation

        # Tunable window lengths for residual momentum.
        self.RESID_MOM_LONG_WINDOW = optuna_helper.suggest_int("resid_mom_long_window", 50, 80) # Tunable long window for residual momentum
        self.RESID_MOM_SHORT_WINDOW = optuna_helper.suggest_int("resid_mom_short_window", 15, 30) # Tunable short window for residual momentum

        # Tunable window length for overnight momentum.
        self.OVERNIGHT_MOM_WINDOW = optuna_helper.suggest_int("overnight_mom_window", 15, 40) # Tunable window for overnight momentum
        
        # Tunable window lengths for illiquidity momentum, adjusted from Parent 1 for better potential.
        self.ILLIQ_MOM_LONG_DECAY = optuna_helper.suggest_int("illiq_mom_long_decay", 90, 150) # Tunable long-term decay window for illiquidity momentum
        self.ILLIQ_MOM_SHORT_DECAY = optuna_helper.suggest_int("illiq_mom_short_decay", 20, 40) # Tunable short-term decay window for illiquidity momentum

        # Tunable clipping for the illiquidity scaling factor.
        self.ILLIQ_MOM_SCALING_FACTOR_CLIP = optuna_helper.suggest_float("illiq_mom_scaling_factor_clip", 1e-4, 1e-2)

    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        # --- Volume Surge Component ---
        # Daily volume in shares
        vol = panel["volume"].unstack("secid")
        # Calculate volume surge: short-term mean volume vs long-term mean volume
        volume_surge = DECAYLINEAR(vol, self.VOL_SURGE_SHORT_WINDOW) / DECAYLINEAR(vol, self.VOL_SURGE_LONG_WINDOW)
        # Rank normalize the volume surge cross-sectionally
        volume_surge_factor = RANK(volume_surge)

        # --- Residual Momentum Component ---
        # Daily total returns for individual securities
        ret = panel["ret"].unstack("secid")
        # Daily return of IMOEX (market return)
        mkt = panel["mkt_ret"].groupby(level="begin").first()

        # Calculate beta with a tunable window.
        beta = REGBETA(ret, mkt, self.BETA_WINDOW)

        # Calculate residuals: security return minus market return adjusted by lagged beta.
        resid = ret.sub(beta.shift(1).mul(mkt, axis=0))

        # Calculate momentum using DECAYLINEAR of residuals.
        long_decay_resid = DECAYLINEAR(resid, self.RESID_MOM_LONG_WINDOW)
        short_decay_resid = DECAYLINEAR(resid, self.RESID_MOM_SHORT_WINDOW)

        # The residual momentum as a ratio of slow and fast smoothed residual components.
        residual_momentum = long_decay_resid / short_decay_resid.where(short_decay_resid != 0, 1e-6)
        # Z-score normalize the residual momentum cross-sectionally for blending.
        residual_momentum_factor = ZSCORE(residual_momentum)

        # --- Overnight Momentum Component ---
        # Calculate overnight return: (open price / previous day's adjusted close) - 1
        open_prices = panel["open"].unstack("secid")
        adj_close_shifted = panel["adj_close"].unstack("secid").shift(1)
        overnight_ret = open_prices.div(adj_close_shifted) - 1

        # Calculate momentum from overnight returns using DECAYLINEAR.
        overnight_momentum = DECAYLINEAR(overnight_ret, self.OVERNIGHT_MOM_WINDOW)
        overnight_momentum_factor = RANK(overnight_momentum)

        # --- Overnight Reversal Component ---
        # Overnight reversal directly uses the overnight return as a short-term reversal signal.
        overnight_reversal = overnight_ret * -1 # Multiply by -1 for reversal interpretation
        overnight_reversal_factor = RANK(overnight_reversal)

        # --- Illiquidity Momentum Component (from Parent 1) ---
        ret_illiq = panel["ret"].unstack("secid") # Daily total returns for individual securities
        volume = panel["volume"].unstack("secid") # Daily volume in shares

        # Calculate Amihud illiquidity: |return| per share volume.
        # Divide volume by 1e6 for scaling and handle division by zero.
        illiq_unscaled = ret_illiq.abs() / (volume.where(volume > 0) / 1e6)  # Absolute return per million shares

        # Dynamically scale illiquidity by the inverse of its interquartile range (IQR).
        iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
        # Ensure IQR is not zero to prevent division by zero.
        iqr = iqr.where(iqr != 0, 1e-6)
        
        # Clip the illiquidity scaling factor (1/iqr) to prevent extreme values.
        scaling_factor = (1 / iqr).clip(upper=1/self.ILLIQ_MOM_SCALING_FACTOR_CLIP)
        illiq = illiq_unscaled * scaling_factor  # Scale illiquidity by 1/IQR

        # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
        long_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_LONG_DECAY)  # Decayed average illiquidity over a longer period
        short_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_SHORT_DECAY)  # Decayed average illiquidity over a shorter period

        illiq_mom = long_term_illiq_mean - short_term_illiq_mean
        illiq_mom_factor = RANK(illiq_mom)

        # --- Combined Factor ---
        # Collect all factors and their corresponding weights for alpha_blend.
        factors_to_blend = [
            volume_surge_factor,
            residual_momentum_factor,
            overnight_momentum_factor,
            illiq_mom_factor,
            overnight_reversal_factor
        ]
        # Using tunable weights for combining the normalized components.
        weights = [
            self.VOLUME_SURGE_WEIGHT,
            self.RESIDUAL_MOMENTUM_WEIGHT,
            self.OVERNIGHT_MOMENTUM_WEIGHT,
            self.ILLIQ_MOM_WEIGHT,
            self.OVERNIGHT_REVERSAL_WEIGHT
        ]

        # Use the alpha_blend helper function to combine and normalize factors.
        combined_factor = alpha_blend(factors_to_blend, weights)

        return combined_factor

# The entrypoint function to instantiate the Factor class and call its entrypoint method
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)