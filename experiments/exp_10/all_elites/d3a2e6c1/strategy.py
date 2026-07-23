from __future__ import annotations

import pandas as pd
import numpy as np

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
        # Tunable window lengths for volume surge, addressing [window_length_tuning] insight
        self.VOL_SURGE_SHORT_WINDOW = optuna_helper.suggest_int("vol_surge_short_window", 8, 15) # Tunable short window for volume surge
        self.VOL_SURGE_LONG_WINDOW = optuna_helper.suggest_int("vol_surge_long_window", 50, 70) # Tunable long window for volume surge

        # Tunable window length for beta calculation, addressing [beta_window_tuning] insight
        self.BETA_WINDOW = optuna_helper.suggest_int("beta_window", 70, 110) # Tunable beta window

        # Tunable window lengths for residual momentum DECAYLINEAR components, addressing [decaylinear_windows_tuning] insight
        self.RESID_MOM_LONG_WINDOW = optuna_helper.suggest_int("resid_mom_long_window", 30, 50) # Tunable long decay window for residual momentum
        self.RESID_MOM_SHORT_WINDOW = optuna_helper.suggest_int("resid_mom_short_window", 5, 20) # Tunable short decay window for residual momentum

        # Tunable weights for combining factor components, addressing [factor_weighting] insight
        self.VOL_SURGE_WEIGHT = optuna_helper.suggest_float("vol_surge_weight", 0.3, 0.7) # Tunable weight for volume surge component
        self.RESID_MOM_WEIGHT = optuna_helper.suggest_float("resid_mom_weight", 0.3, 0.7) # Tunable weight for residual momentum component

        # Tunable weight for the new interaction term, exploring [new_mechanism_search] insight
        self.INTERACTION_WEIGHT = optuna_helper.suggest_float("interaction_weight", 0.01, 0.3) # Tunable weight for the interaction term

    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        # --- Volume Surge Component ---
        # Daily volume in shares
        vol = panel["volume"].unstack("secid")
        # Calculate volume surge: short-term mean volume vs long-term mean volume
        # This captures a burst of unusually high volume, indicating attention.
        # Using tunable window lengths for volume surge.
        volume_surge = TS_MEAN(vol, self.VOL_SURGE_SHORT_WINDOW) / TS_MEAN(vol, self.VOL_SURGE_LONG_WINDOW)
        # Rank normalize the volume surge cross-sectionally to make it comparable
        # Retaining RANK for normalization consistency and robustness against outliers.
        volume_surge_ranked = RANK(volume_surge)

        # --- Residual Momentum Component ---
        # Daily total returns for individual securities
        ret = panel["ret"].unstack("secid")
        # Daily return of IMOEX (market return), constant across securities for each day
        mkt = panel["mkt_ret"].groupby(level="begin").first()

        # Calculate beta with an adjusted tunable window to capture dynamic market exposure.
        beta = REGBETA(ret, mkt, self.BETA_WINDOW)

        # Calculate residuals: security return minus market return adjusted by lagged beta.
        # beta.shift(1) prevents look-ahead bias, using the previous day's beta to calculate today's residual.
        resid = ret.sub(beta.shift(1).mul(mkt, axis=0))

        # Calculate momentum using DECAYLINEAR of residuals.
        # Using tunable decay windows for both long and short components.
        long_decay_resid = DECAYLINEAR(resid, self.RESID_MOM_LONG_WINDOW)
        short_decay_resid = DECAYLINEAR(resid, self.RESID_MOM_SHORT_WINDOW)

        # The residual momentum is the difference between slow and fast smoothed residual components.
        residual_momentum = long_decay_resid - short_decay_resid
        # Rank normalize the residual momentum cross-sectionally for blending.
        residual_momentum_ranked = RANK(residual_momentum)

        # --- Interaction Term ---
        # New interaction between volume surge and residual momentum, scaled by a tunable weight.
        # This explores synergistic effects between these two components.
        interaction_term = volume_surge_ranked * residual_momentum_ranked

        # --- Combined Factor ---
        # Combine the normalized volume surge, residual momentum components, and the interaction term.
        # Using tunable weights for each component, addressing the [factor_weighting] insight.
        combined_factor = (self.VOL_SURGE_WEIGHT * volume_surge_ranked) + \
                          (self.RESID_MOM_WEIGHT * residual_momentum_ranked) + \
                          (self.INTERACTION_WEIGHT * interaction_term)

        # Rank the combined factor cross-sectionally to generate the final factor.
        # Higher ranks indicate a stronger combined signal.
        return RANK(combined_factor)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)