from __future__ import annotations

import pandas as pd
import numpy as np

from helper import EMA, RANK, TS_MEAN, ZSCORE, REGBETA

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
        # Tunable parameters for the volume surge factor
        self.VOLUME_SURGE_SHORT_WINDOW = optuna_helper.suggest_int("volume_surge_short_window", 5, 20) # Tunable short window for volume surge mean
        self.VOLUME_SURGE_LONG_WINDOW = optuna_helper.suggest_int("volume_surge_long_window", 40, 60) # Tunable long window for volume surge mean
        self.EMA_DECAY_WINDOW = optuna_helper.suggest_int("ema_decay_window", 3, 10) # Tunable decay window for EMA smoothing of volume surge

        # Tunable parameters for the echo momentum factor
        self.ECHO_MOMENTUM_SHORT_SHIFT = optuna_helper.suggest_int("echo_momentum_short_shift", 80, 120)  # Tunable shift for the short end of echo momentum
        self.ECHO_MOMENTUM_LONG_SHIFT = optuna_helper.suggest_int("echo_momentum_long_shift", 180, 220)  # Tunable shift for the long end of echo momentum

        # Tunable weights for combining factors
        self.weight_volume_surge = optuna_helper.suggest_float("weight_volume_surge", 0.3, 0.7)  # Tunable weight for the volume surge component
        self.weight_echo_momentum = optuna_helper.suggest_float("weight_echo_momentum", 0.3, 0.7)  # Tunable weight for the echo momentum component

        # Tunable parameters for macro factor interaction
        self.MACRO_DIFF_WEIGHT = optuna_helper.suggest_float("macro_diff_weight", 0.0, 0.3) # Weight for new macro interaction term
        self.USDRUB_TREND_WINDOW = optuna_helper.suggest_int("usdrub_trend_window", 20, 60) # Tunable window for USDRUB trend
        self.BRENT_TREND_WINDOW = optuna_helper.suggest_int("brent_trend_window", 20, 60) # Tunable window for Brent trend


    def entrypoint(self, panel: pd.DataFrame) -> pd.DataFrame:
        # Unstack necessary columns from the panel
        vol = panel["volume"].unstack("secid")
        px = panel["adj_close"].unstack("secid")
        mkt_ret = panel["mkt_ret"].unstack("secid") # Market returns for beta neutralization
        usdrub = panel["usdrub"].unstack("secid") # USDRUB exchange rate
        brent = panel["brent"].unstack("secid") # Brent oil price index

        # --- Volume Surge Factor ---
        # Calculate the surge as a ratio of short-term mean volume to long-term mean volume.
        # Window lengths are now tunable via self.VOLUME_SURGE_SHORT_WINDOW and self.VOLUME_SURGE_LONG_WINDOW.
        surge_ratio = TS_MEAN(vol, self.VOLUME_SURGE_SHORT_WINDOW) / TS_MEAN(vol, self.VOLUME_SURGE_LONG_WINDOW)
        # Apply Exponential Moving Average (EMA) to the surge ratio for smoothing.
        # Decay window is now tunable via self.EMA_DECAY_WINDOW.
        smoothed_surge_ratio = EMA(surge_ratio, self.EMA_DECAY_WINDOW)
        # Apply cross-sectional ZSCORE to standardize the smoothed surge ratio.
        zscored_surge = ZSCORE(smoothed_surge_ratio)
        # Rank the standardized surge cross-sectionally.
        rank_surge = RANK(zscored_surge)

        # --- Echo Momentum Factor (Beta-Neutralized) ---
        # Calculate 'echo' momentum: return over an intermediate past period
        # Shift periods are now tunable via self.ECHO_MOMENTUM_SHORT_SHIFT and self.ECHO_MOMENTUM_LONG_SHIFT.
        echo_momentum = px.shift(self.ECHO_MOMENTUM_SHORT_SHIFT) / px.shift(self.ECHO_MOMENTUM_LONG_SHIFT) - 1.0

        # Beta-neutralize echo_momentum using market returns.
        # Calculate beta using a rolling regression of asset returns on market returns.
        beta = REGBETA(panel["ret"].unstack("secid"), mkt_ret, self.ECHO_MOMENTUM_LONG_SHIFT) # Use momentum long shift as beta window
        # Subtract the market-driven component from echo momentum to get the residual.
        echo_momentum_beta_neutralized = echo_momentum - beta.shift(1) * mkt_ret # Shift beta to avoid lookahead
        
        # Handle potential NaNs from beta calculation or shifts by filling with cross-sectional mean.
        echo_momentum_beta_neutralized = echo_momentum_beta_neutralized.fillna(echo_momentum_beta_neutralized.mean(axis=1))

        # Rank the beta-neutralized echo momentum cross-sectionally
        rank_echo = RANK(ZSCORE(echo_momentum_beta_neutralized))

        # --- New Macro Interaction Factor ---
        # Calculate USDRUB trend
        usdrub_returns = ZSCORE(usdrub.pct_change().rolling(self.USDRUB_TREND_WINDOW).mean())
        # Calculate Brent trend
        brent_returns = ZSCORE(brent.pct_change().rolling(self.BRENT_TREND_WINDOW).mean())

        # New interaction: difference between Z-scored USDRUB and Brent trends
        macro_diff_interaction = ZSCORE(usdrub_returns - brent_returns)
        macro_diff_interaction = macro_diff_interaction.ffill().fillna(macro_diff_interaction.mean())

        # --- Combined Factor ---
        # Combine the ranked factors using tunable weights.
        # Weights self.weight_volume_surge and self.weight_echo_momentum are now tunable.
        combined_factor = (rank_surge * self.weight_volume_surge) + \
                          (rank_echo * self.weight_echo_momentum) + \
                          (macro_diff_interaction * self.MACRO_DIFF_WEIGHT)

        # Return the final ranked combined factor
        return RANK(combined_factor)

# The entrypoint function to instantiate the Factor class and call its entrypoint method
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    return Factor().entrypoint(panel)