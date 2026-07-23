from __future__ import annotations

import pandas as pd

from helper import DECAYLINEAR, RANK, REGBETA, TS_MEAN, ZSCORE, TS_STD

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
        # Tunable window lengths for volume surge
        self.volume_surge_short_window = optuna_helper.suggest_int("volume_surge_short_window", 7, 15) # Optimized range for short volume window
        self.volume_surge_long_window = optuna_helper.suggest_int("volume_surge_long_window", 40, 80) # Optimized range for long volume window
        self.volume_surge_weight = optuna_helper.suggest_float("volume_surge_weight", 0.2, 0.4) # Tunable weight for volume surge component

        # Tunable window length for beta calculation
        self.beta_window = optuna_helper.suggest_int("beta_window", 50, 70) # Tunable beta window for better responsiveness

        # Tunable window lengths for residual momentum
        self.resid_mom_long_window = optuna_helper.suggest_int("resid_mom_long_window", 50, 100) # Optimized range for long residual momentum window
        self.resid_mom_short_window = optuna_helper.suggest_int("resid_mom_short_window", 15, 30) # Optimized range for short residual momentum window
        self.residual_momentum_weight = optuna_helper.suggest_float("residual_momentum_weight", 0.2, 0.4) # Tunable weight for residual momentum component

        # Tunable window length for overnight momentum
        self.overnight_mom_window = optuna_helper.suggest_int("overnight_mom_window", 15, 25) # Optimized range for overnight momentum window
        self.overnight_momentum_weight = optuna_helper.suggest_float("overnight_momentum_weight", 0.1, 0.3) # Tunable weight for overnight momentum component

        # Tunable window lengths for illiquidity momentum
        self.illiq_mom_long_window = optuna_helper.suggest_int("illiq_mom_long_window", 90, 150) # Optimized range for long illiquidity momentum window
        self.illiq_mom_short_window = optuna_helper.suggest_int("illiq_mom_short_window", 40, 80) # Optimized range for short illiquidity momentum window
        self.illiq_mom_weight = optuna_helper.suggest_float("illiq_mom_weight", 0.1, 0.3) # Tunable weight for illiquidity momentum component

    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        # --- Volume Surge Component ---
        # Daily volume in shares
        vol = panel["volume"].unstack("secid")
        # Calculate volume surge: short-term mean volume vs long-term mean volume
        # This captures a burst of unusually high volume, indicating attention.
        volume_surge = TS_MEAN(vol, self.volume_surge_short_window) / TS_MEAN(vol, self.volume_surge_long_window)
        # Rank normalize the volume surge cross-sectionally to make it comparable
        volume_surge_factor = RANK(volume_surge)

        # --- Residual Momentum Component ---
        # Daily total returns for individual securities
        ret = panel["ret"].unstack("secid")
        # Daily return of IMOEX (market return), constant across securities for each day
        mkt = panel["mkt_ret"].groupby(level="begin").first()

        # Calculate beta with a tunable window to capture dynamic market exposure.
        beta = REGBETA(ret, mkt, self.beta_window)

        # Calculate residuals: security return minus market return adjusted by lagged beta.
        # beta.shift(1) prevents look-ahead bias, using the previous day's beta to calculate today's residual.
        resid = ret.sub(beta.shift(1).mul(mkt, axis=0))

        # Calculate momentum using DECAYLINEAR of residuals.
        # Using tunable windows for slow and fast components.
        long_decay_resid = DECAYLINEAR(resid, self.resid_mom_long_window)
        short_decay_resid = DECAYLINEAR(resid, self.resid_mom_short_window)

        # The residual momentum is the difference between slow and fast smoothed residual components.
        residual_momentum = long_decay_resid - short_decay_resid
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
        overnight_momentum = DECAYLINEAR(overnight_ret, self.overnight_mom_window)
        overnight_momentum_factor = RANK(overnight_momentum)

        # --- Illiquidity Momentum Component ---
        # Daily total returns for individual securities
        ret = panel["ret"].unstack("secid")
        # Daily turnover in rubles
        value = panel["value"].unstack("secid")

        # Calculate Amihud illiquidity: |return| per ruble of volume
        # Handle division by zero by using .where(value > 0) to avoid infinite values.
        illiq_unscaled = ret.abs() / value.where(value > 0)

        # Scale illiquidity by the inverse of its rolling standard deviation.
        std_dev = TS_STD(illiq_unscaled, 60)
        # Ensure std_dev is not zero to prevent division by zero, use a small epsilon if it is.
        std_dev = std_dev.where(std_dev != 0, 1e-6)
        illiq = illiq_unscaled * (1 / std_dev)

        # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
        # Using tunable window lengths.
        long_term_illiq_mean = TS_MEAN(illiq, self.illiq_mom_long_window)
        short_term_illiq_mean = DECAYLINEAR(illiq, self.illiq_mom_short_window)

        # The illiquidity momentum indicates if illiquidity is increasing (positive) or decreasing (negative)
        illiq_mom = long_term_illiq_mean - short_term_illiq_mean
        illiq_mom_factor = RANK(illiq_mom)

        # --- Combined Factor ---
        # Collect all factors and their corresponding weights for alpha_blend.
        factors_to_blend = [
            volume_surge_factor,
            residual_momentum_factor,
            overnight_momentum_factor,
            illiq_mom_factor
        ]
        # Tunable weights for combining the normalized components.
        weights = [
            self.volume_surge_weight,
            self.residual_momentum_weight,
            self.overnight_momentum_weight,
            self.illiq_mom_weight
        ]

        # Use the alpha_blend helper function to combine and normalize factors.
        combined_factor = alpha_blend(factors_to_blend, weights)

        return combined_factor

# The entrypoint function to instantiate the Factor class and call its entrypoint method
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)