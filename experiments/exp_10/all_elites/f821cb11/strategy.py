from __future__ import annotations

import pandas as pd

from helper import DECAYLINEAR, RANK, REGBETA, TS_MEAN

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
        # Tunable window lengths for volume surge components.
        # These parameters allow the model to adapt the responsiveness of the volume surge signal.
        self.VOL_SURGE_SHORT_WINDOW = optuna_helper.suggest_int("vol_surge_short_window", 5, 20) # Tunable short window for volume surge
        self.VOL_SURGE_LONG_WINDOW = optuna_helper.suggest_int("vol_surge_long_window", 40, 80) # Tunable long window for volume surge

        # Tunable window for beta calculation
        self.BETA_WINDOW = optuna_helper.suggest_int("beta_window", 60, 120) # Tunable window for REGBETA calculation

        # Tunable decay lengths for residual momentum components.
        # These are kept fixed for now, as per parent's successful configuration.
        self.RESID_MOM_LONG_DECAY = 40
        self.RESID_MOM_SHORT_DECAY = 10

        # Tunable Weights for Combined Factor
        # Introducing tunable weights for each ranked component to optimize their contribution.
        self.VOL_SURGE_WEIGHT = optuna_helper.suggest_float("vol_surge_weight", 0.5, 1.5) # Tunable weight for volume surge component
        self.RESID_MOM_WEIGHT = optuna_helper.suggest_float("resid_mom_weight", 0.5, 1.5) # Tunable weight for residual momentum component

    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        # --- Volume Surge Component ---
        # Daily volume in shares
        vol = panel["volume"].unstack("secid")

        # Calculate volume surge: short-term mean volume vs long-term mean volume
        # This captures a burst of unusually high volume, indicating attention.
        # Using tunable window lengths for volume surge to explore better optimization.
        volume_surge = TS_MEAN(vol, self.VOL_SURGE_SHORT_WINDOW) / TS_MEAN(vol, self.VOL_SURGE_LONG_WINDOW)
        # Rank normalize the volume surge cross-sectionally to make it comparable
        # Using RANK instead of ZSCORE to explore alternative normalizations for robustness.
        volume_surge_ranked = RANK(volume_surge)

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
        # Using fixed 40-bar and 10-bar DECAYLINEAR for slower and faster components as established by parent.
        long_decay_resid = DECAYLINEAR(resid, self.RESID_MOM_LONG_DECAY)
        short_decay_resid = DECAYLINEAR(resid, self.RESID_MOM_SHORT_DECAY)

        # The residual momentum is the difference between slow and fast smoothed residual components.
        residual_momentum = long_decay_resid - short_decay_resid
        # Rank normalize the residual momentum cross-sectionally for blending, consistent with volume surge.
        residual_momentum_ranked = RANK(residual_momentum)

        # --- Combined Factor ---
        # Combine the normalized volume surge and residual momentum components with tunable weights.
        # This blending aims to create a more robust single factor, leveraging two distinct alpha sources.
        # Tunable weights allow for optimization of their relative importance.
        combined_factor = (self.VOL_SURGE_WEIGHT * volume_surge_ranked) + \
                          (self.RESID_MOM_WEIGHT * residual_momentum_ranked)

        # Rank the combined factor cross-sectionally to generate the final factor.
        # Higher ranks indicate a stronger combined signal.
        return RANK(combined_factor)

# The entrypoint function to instantiate the Factor class and call its entrypoint method
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)