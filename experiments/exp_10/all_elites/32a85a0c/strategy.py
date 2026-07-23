from __future__ import annotations

import pandas as pd

from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

# Placeholder for Optuna-like suggestion functions. In a real harness, these would come from Optuna.
class OptunaHelper:
    def suggest_int(self, name, low, high, step=1):
        # For static execution, return a default value within the range.
        # This ensures the code runs outside of the Optuna environment with sensible defaults.
        return (low + high) // 2

    def suggest_float(self, name, low, high, step=None):
        # For static execution, return a default value within the range.
        # This ensures the code runs outside of the Optuna environment with sensible defaults.
        return (low + high) / 2.0

# Instantiate the helper for parameter suggestions
optuna_helper = OptunaHelper()

class Factor:
    def __init__(self):
        # Tunable decay lengths for volume surge components.
        # These parameters allow the model to adapt the responsiveness of the volume surge signal.
        self.decay_short_vol_surge = optuna_helper.suggest_int("decay_short_vol_surge", 15, 25) # Tunable decay for short-term volume surge
        self.decay_long_vol_surge = optuna_helper.suggest_int("decay_long_vol_surge", 70, 100) # Tunable decay for long-term volume surge

        # Tunable window for beta calculation
        self.BETA_WINDOW = optuna_helper.suggest_int("beta_window", 40, 80) # Tunable window for REGBETA calculation

        # Tunable decay lengths for residual momentum components.
        self.RESID_MOM_LONG_DECAY = optuna_helper.suggest_int("resid_mom_long_decay", 40, 60) # Tunable decay for long-term residual momentum
        self.RESID_MOM_SHORT_DECAY = optuna_helper.suggest_int("resid_mom_short_decay", 10, 20) # Tunable decay for short-term residual momentum

        # Tunable window lengths for illiquidity momentum
        self.ILLIQ_MOM_LONG_WINDOW = optuna_helper.suggest_int("illiq_mom_long_window", 100, 150) # Tunable long window for illiquidity momentum
        self.ILLIQ_MOM_SHORT_WINDOW = optuna_helper.suggest_int("illiq_mom_short_window", 20, 40) # Tunable short window for illiquidity momentum
        self.MIN_IQR = 1e-5  # Minimum Interquartile Range to prevent division by zero or extreme scaling

        # Tunable Weights for Combined Factor
        # Introducing tunable weights for each z-scored component to optimize their contribution.
        self.VOL_SURGE_WEIGHT = optuna_helper.suggest_float("vol_surge_weight", 0.5, 1.5) # Tunable weight for volume surge component
        self.RESID_MOM_WEIGHT = optuna_helper.suggest_float("resid_mom_weight", 0.5, 1.5) # Tunable weight for residual momentum component
        self.ILLIQ_MOM_WEIGHT = optuna_helper.suggest_float("illiq_mom_weight", 0.5, 1.5) # Tunable weight for illiquidity momentum component
        self.ILLIQ_VOL_INTERACTION_WEIGHT = optuna_helper.suggest_float("illiq_vol_interaction_weight", 0.5, 1.5) # Tunable weight for the illiquidity-volume interaction term

    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        # --- Volume Surge Component ---
        # Daily volume in shares
        vol = panel["volume"].unstack("secid")

        # Calculate volume surge using DECAYLINEAR: short-term decayed mean volume vs long-term decayed mean volume
        # This captures a burst of unusually high volume while allowing for adaptive decay.
        volume_surge = DECAYLINEAR(vol, self.decay_short_vol_surge) / DECAYLINEAR(vol, self.decay_long_vol_surge)
        # Z-score normalize the volume surge cross-sectionally to make it comparable
        volume_surge_zscore = ZSCORE(volume_surge)

        # --- Residual Momentum Component ---
        # Daily total returns for individual securities
        ret = panel["ret"].unstack("secid")
        # Daily return of IMOEX (market return), constant across securities for each day
        mkt = panel["mkt_ret"].groupby(level="begin").first()

        # Calculate beta with a tunable window to capture dynamic market exposure.
        beta = REGBETA(ret, mkt, self.BETA_WINDOW)

        # Calculate residuals: security return minus market return adjusted by lagged beta.
        # beta.shift(1) prevents look-ahead bias.
        resid = ret.sub(beta.shift(1).mul(mkt, axis=0))

        # Calculate momentum using DECAYLINEAR of residuals, with tunable decay lengths.
        long_decay_resid = DECAYLINEAR(resid, self.RESID_MOM_LONG_DECAY)
        short_decay_resid = DECAYLINEAR(resid, self.RESID_MOM_SHORT_DECAY)

        # The residual momentum is the difference between slow and fast smoothed residual components.
        residual_momentum = long_decay_resid - short_decay_resid
        # Z-score normalize the residual momentum cross-sectionally for blending.
        residual_momentum_zscore = ZSCORE(residual_momentum)

        # --- Illiquidity Momentum Component ---
        # Daily turnover in rubles
        value = panel["value"].unstack("secid")

        # Calculate Amihud illiquidity: |return| per ruble of volume
        # Handle division by zero by using .where(value > 0) to avoid infinite values.
        illiq_unscaled = ret.abs() / value.where(value > 0)

        # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
        # This makes the illiquidity metric more comparable across different periods and securities.
        iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
        # Ensure IQR is not zero or extremely small to prevent division by zero or excessive scaling.
        iqr = iqr.clip(lower=self.MIN_IQR)
        illiq = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization

        # Calculate illiquidity momentum using DECAYLINEAR for smoother, adaptively weighted averages.
        # This replaces simple rolling means to align with other momentum components and improve responsiveness.
        long_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_LONG_WINDOW)
        short_term_illiq_mean = DECAYLINEAR(illiq, self.ILLIQ_MOM_SHORT_WINDOW)

        # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
        illiq_mom = long_term_illiq_mean - short_term_illiq_mean
        # Z-score normalize the illiquidity momentum cross-sectionally for blending.
        illiq_mom_zscore = ZSCORE(illiq_mom)

        # --- Combined Factor ---
        # Combine the normalized volume surge, residual momentum, and illiquidity momentum components.
        # This aims to create a more robust single factor by leveraging multiple distinct alpha sources.
        # Weights are now tunable to allow for optimization of their relative importance.

        # Calculate the interaction term: illiquidity momentum amplified by low volume surge.
        # A small epsilon is added to volume_surge_zscore to prevent division by zero if it's exactly zero.
        # This interaction term hypothesizes that illiquidity is more significant when volume surge is not present.
        interaction_term = illiq_mom_zscore * (1 / (volume_surge_zscore + 1e-6))

        combined_factor = (self.VOL_SURGE_WEIGHT * volume_surge_zscore) + \
                          (self.RESID_MOM_WEIGHT * residual_momentum_zscore) + \
                          (self.ILLIQ_MOM_WEIGHT * illiq_mom_zscore) + \
                          (self.ILLIQ_VOL_INTERACTION_WEIGHT * interaction_term)

        # Rank the combined factor cross-sectionally to generate the final factor.
        # Higher ranks indicate a stronger combined signal.
        return RANK(combined_factor)

# The entrypoint function to instantiate the Factor class and call its entrypoint method
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)