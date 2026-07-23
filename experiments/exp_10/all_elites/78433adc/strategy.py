from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, REGBETA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Define window lengths as configurable parameters
    # These can be tuned in future mutations for optimal performance
    VOLUME_SURGE_SHORT_WINDOW = 5  # Short window for volume surge, e.g., a week
    VOLUME_SURGE_LONG_WINDOW = 49  # Long window for volume surge, e.g., two months
    ECHO_MOMENTUM_SHORT_SHIFT = 126  # Shift for the short end of echo momentum (approx 6 months)
    ECHO_MOMENTUM_LONG_SHIFT = 252  # Shift for the long end of echo momentum (approx 12 months)
    BETA_WINDOW = 252 # Window for calculating market beta

    # --- Volume Surge Factor (from Parent 1) ---
    # Calculate raw volume data per security
    vol = panel["volume"].unstack("secid")
    # Calculate a volume surge signal: ratio of short-term average volume to long-term average volume
    # Higher values indicate a recent surge in volume relative to its historical baseline
    surge = TS_MEAN(vol, VOLUME_SURGE_SHORT_WINDOW) / TS_MEAN(vol, VOLUME_SURGE_LONG_WINDOW)
    # Rank the volume surge cross-sectionally to normalize and create a comparative signal
    rank_surge = RANK(surge)

    # --- Echo Momentum Factor (from Parent 2) ---
    # Get adjusted close prices for momentum calculation
    px = panel["adj_close"].unstack("secid")
    # Calculate market returns, needed for beta calculation
    mkt_ret = panel["mkt_ret"].unstack("secid")
    # Calculate security returns
    sec_ret = panel["ret"].unstack("secid")

    # Calculate beta for each security against the market return
    beta = REGBETA(sec_ret, mkt_ret, BETA_WINDOW)
    # Shift beta to avoid lookahead bias, as beta for t is used to neutralize returns at t
    beta_shifted = beta.shift(1)

    # Calculate residual returns by subtracting the market-driven component
    residual_ret = sec_ret - beta_shifted * mkt_ret
    # Calculate 'echo' momentum based on residualized returns
    # Cumulative sum of residual returns over a shifted period represents residual price movement
    residual_px = (1 + residual_ret).cumprod()

    # Calculate echo momentum from the residual price path
    # This aims to capture the momentum that is not influenced by very recent price action
    echo_residual = residual_px.shift(ECHO_MOMENTUM_SHORT_SHIFT) / residual_px.shift(ECHO_MOMENTUM_LONG_SHIFT) - 1.0
    # Rank the echo momentum cross-sectionally
    rank_echo = RANK(echo_residual)

    # --- Combined Factor ---
    # Define weights for each factor. These can be tuned in future mutations.
    # The volume surge factor showed some positive signal, but echo momentum was stronger.
    # Assigning a smaller weight to volume surge to balance their contributions.
    WEIGHT_SURGE = 0.2
    WEIGHT_ECHO = 0.8

    # Combine the two ranked factors with optimized weights
    # This assumes both signals carry independent predictive power and contribute positively
    # The weighted sum of ranks creates a new cross-sectional ordering
    combined_factor = WEIGHT_SURGE * rank_surge + WEIGHT_ECHO * rank_echo

    # Return the combined factor, which is already cross-sectionally ranked by its components
    return combined_factor