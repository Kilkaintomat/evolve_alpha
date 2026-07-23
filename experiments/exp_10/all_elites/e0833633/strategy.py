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
        # Replaced hardcoded weights with Optuna-tunable parameters, addressing [component_weighting] rigidity.
        self.VOLUME_SURGE_WEIGHT = optuna_helper.suggest_float("volume_surge_weight", 0.1, 0.5) # Tunable weight for volume surge component
        self.RESIDUAL_MOMENTUM_WEIGHT = optuna_helper.suggest_float("residual_momentum_weight", 0.1, 0.5) # Tunable weight for residual momentum component
        self.OVERNIGHT_MOMENTUM_WEIGHT = optuna_helper.suggest_float("overnight_momentum_weight", 0.1, 0.4) # Tunable weight for overnight momentum component
        self.ILLIQ_MOM_WEIGHT = optuna_helper.suggest_float("illiq_mom_weight", 0.1, 0.4) # Tunable weight for illiquidity momentum component
        self.OVERNIGHT_REVERSAL_WEIGHT = optuna_helper.suggest_float("overnight_reversal_weight", 0.05, 0.3) # Tunable weight for overnight reversal component

        # Tunable window lengths for volume surge, addressing [window_length_optimization] rigidity.
        self.VOL_SURGE_SHORT_WINDOW = optuna_helper.suggest_int("vol_surge_short_window", 10, 30) # Tunable short window for volume surge
        self.VOL_SURGE_LONG_WINDOW = optuna_helper.suggest_int("vol_surge_long_window", 50, 100) # Tunable long window for volume surge

        # Tunable window length for beta calculation, addressing [beta_window_optimization] rigidity.
        self.BETA_WINDOW = optuna_helper.suggest_int("beta_window", 40, 80) # Tunable window for beta calculation

        # Tunable window lengths for residual momentum, addressing [decaylinear_window_optimization] rigidity.
        # Narrowed ranges for more focused tuning based on observed performance.
        self.RESID_MOM_LONG_WINDOW = optuna_helper.suggest_int("resid_mom_long_window", 50, 80) # Tunable long window for residual momentum
        self.RESID_MOM_SHORT_WINDOW = optuna_helper.suggest_int("resid_mom_short_window", 15, 30) # Tunable short window for residual momentum

        # Tunable window length for overnight momentum, addressing rigidity.
        self.OVERNIGHT_MOM_WINDOW = optuna_helper.suggest_int("overnight_mom_window", 15, 40) # Tunable window for overnight momentum

        # Tunable window lengths for illiquidity momentum, addressing [illiquidity_window_optimization] rigidity.
        # Narrowed ranges for more focused tuning based on observed performance.
        self.ILLIQ_MOM_LONG_WINDOW = optuna_helper.suggest_int("illiq_mom_long_window", 100, 150) # Tunable long window for illiquidity momentum
        self.ILLIQ_MOM_SHORT_WINDOW = optuna_helper.suggest_int("illiq_mom_short_window", 30, 60) # Tunable short window for illiquidity momentum

    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        # --- Volume Surge Component ---
        # Daily volume in shares
        vol = panel["volume"].unstack("secid")
        # Calculate volume surge: short-term mean volume vs long-term mean volume
        # This captures a burst of unusually high volume, indicating attention.
        # Using tunable windows for volume surge.
        volume_surge = DECAYLINEAR(vol, self.VOL_SURGE_SHORT_WINDOW) / DECAYLINEAR(vol, self.VOL_SURGE_LONG_WINDOW)
        # Rank normalize the volume surge cross-sectionally to make it comparable
        volume_surge_factor = RANK(volume_surge)

        # --- Residual Momentum Component ---
        # Daily total returns for individual securities
        ret = panel["ret"].unstack("secid")
        # Daily return of IMOEX (market return), constant across securities for each day
        mkt = panel["mkt_ret"].groupby(level="begin").first()

        # Calculate beta with a tunable window to capture dynamic market exposure.
        beta = REGBETA(ret, mkt, self.BETA_WINDOW)

        # Calculate residuals: security return minus market return adjusted by lagged beta.
        # beta.shift(1) prevents look-ahead bias, using the previous day's beta to calculate today's residual.
        resid = ret.sub(beta.shift(1).mul(mkt, axis=0))

        # Calculate momentum using DECAYLINEAR of residuals.
        # Using tunable DECAYLINEAR windows for slower and faster components.
        long_decay_resid = DECAYLINEAR(resid, self.RESID_MOM_LONG_WINDOW)
        short_decay_resid = DECAYLINEAR(resid, self.RESID_MOM_SHORT_WINDOW)

        # The residual momentum is a ratio of slow and fast smoothed residual components to explore new mechanism interactions.
        residual_momentum = long_decay_resid / short_decay_resid.where(short_decay_resid != 0, 1e-6)
        # Z-score normalize the residual momentum cross-sectionally for blending.
        residual_momentum_factor = ZSCORE(residual_momentum)

        # --- Overnight Momentum Component ---
        # Calculate overnight return: (open price / previous day's adjusted close) - 1
        # This captures the price movement between market close and next day's open.
        open_prices = panel["open"].unstack("secid")
        adj_close_shifted = panel["adj_close"].unstack("secid").shift(1)
        overnight_ret = open_prices.div(adj_close_shifted) - 1

        # Calculate momentum from overnight returns using DECAYLINEAR to smooth the signal.
        # A tunable window is used to capture recent overnight price trends.
        overnight_momentum = DECAYLINEAR(overnight_ret, self.OVERNIGHT_MOM_WINDOW)
        overnight_momentum_factor = RANK(overnight_momentum)

        # --- Overnight Reversal Component (New) ---
        # Overnight reversal directly uses the overnight return as a short-term reversal signal.
        # Negative overnight return suggests a reversal is likely in the next trading day.
        overnight_reversal = overnight_ret * -1 # Multiply by -1 as positive overnight return suggests negative reversal pressure
        overnight_reversal_factor = RANK(overnight_reversal)

        # --- Illiquidity Momentum Component ---
        # Daily total returns for individual securities
        ret = panel["ret"].unstack("secid")
        # Daily turnover in rubles
        value = panel["value"].unstack("secid")

        # Calculate Amihud illiquidity: |return| per ruble of volume
        # Handle division by zero by using .where(value > 0) to avoid infinite values.
        illiq_unscaled = ret.abs() / value.where(value > 0)

        # Dynamically scale illiquidity by the inverse of its interquartile range (IQR).
        # This leverages a previously beneficial scaling method for better cross-sectional comparability.
        iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
        # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is.
        iqr = iqr.where(iqr != 0, 1e-6)
        illiq = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization

        # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
        # Using DECAYLINEAR for both long and short averages, with tunable window lengths to ensure consistency.
        long_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_LONG_WINDOW)
        short_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_SHORT_WINDOW)

        # The illiquidity momentum indicates if illiquidity is increasing (positive) or decreasing (negative)
        illiq_mom = long_term_illiq_mean - short_term_illiq_mean
        illiq_mom_factor = RANK(illiq_mom)

        # --- Combined Factor ---
        # Collect all factors and their corresponding weights for alpha_blend.
        factors_to_blend = [
            volume_surge_factor,
            residual_momentum_factor,
            overnight_momentum_factor,
            illiq_mom_factor,
            overnight_reversal_factor # Include the new overnight reversal factor
        ]
        # Using tunable weights for combining the normalized components.
        weights = [
            self.VOLUME_SURGE_WEIGHT,
            self.RESIDUAL_MOMENTUM_WEIGHT,
            self.OVERNIGHT_MOMENTUM_WEIGHT,
            self.ILLIQ_MOM_WEIGHT,
            self.OVERNIGHT_REVERSAL_WEIGHT # Include the new weight
        ]

        # Use the alpha_blend helper function to combine and normalize factors.
        combined_factor = alpha_blend(factors_to_blend, weights)

        return combined_factor

# The entrypoint function to instantiate the Factor class and call its entrypoint method
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)