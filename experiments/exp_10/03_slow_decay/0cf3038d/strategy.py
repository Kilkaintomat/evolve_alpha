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
    ECHO_MOMENTUM_SHORT_SHIFT_2 = 63 # New shift for a second echo momentum component (approx 3 months)
    ECHO_MOMENTUM_LONG_SHIFT_2 = 126 # New shift for a second echo momentum component (approx 6 months)
    BETA_WINDOW = 126 # Adjusted window for beta estimation to be more responsive (from 252)
    LAG_BETA = 1 # Lag for applying estimated beta

    # Weights for combining the ranked factors
    SURGE_WEIGHT = 0.3 # Adjusted weight for the volume surge factor
    ECHO_WEIGHT = 0.4 # Adjusted weight for the first echo momentum factor
    ECHO_2_WEIGHT = 0.3 # Weight for the new second echo momentum factor

    # --- Volume Surge Factor (from Parent 1) ---
    # Calculate raw volume data per security
    vol = panel["volume"].unstack("secid")
    # Calculate a volume surge signal: ratio of short-term average volume to long-term average volume
    # Higher values indicate a recent surge in volume relative to its historical baseline
    surge = TS_MEAN(vol, VOLUME_SURGE_SHORT_WINDOW) / TS_MEAN(vol, VOLUME_SURGE_LONG_WINDOW)
    # Rank the volume surge cross-sectionally to normalize and create a comparative signal
    rank_surge = RANK(surge)

    # --- Echo Momentum Factor (from Parent 2) ---
    # Get adjusted close prices and market returns for momentum and beta calculation
    px = panel["adj_close"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    ret = panel["ret"].unstack("secid")

    # Calculate beta for each security using REGBETA
    # Beta is lagged to avoid look-ahead bias
    beta = REGBETA(ret, mkt_ret, BETA_WINDOW).shift(LAG_BETA)

    # Calculate market-residual returns (alpha)
    # This neutralizes the market's influence on individual stock returns
    residual_ret = ret - beta * mkt_ret

    # Calculate cumulative residual returns to form a 'residual price' series
    # This allows for momentum calculation on the market-neutral component
    residual_px = (1 + residual_ret).cumprod()

    # Calculate 'echo' momentum from the residual price series
    # This captures the market-neutral momentum over intermediate past periods
    # First echo momentum component
    echo = residual_px.shift(ECHO_MOMENTUM_SHORT_SHIFT) / residual_px.shift(ECHO_MOMENTUM_LONG_SHIFT) - 1.0
    # Rank the echo momentum cross-sectionally
    rank_echo = RANK(echo)

    # Second echo momentum component with different shifts, to capture different momentum cycles
    echo_2 = residual_px.shift(ECHO_MOMENTUM_SHORT_SHIFT_2) / residual_px.shift(ECHO_MOMENTUM_LONG_SHIFT_2) - 1.0
    # Rank the second echo momentum cross-sectionally
    rank_echo_2 = RANK(echo_2)

    # --- Combined Factor ---
    # Combine the three ranked factors using a weighted sum
    # This allows for tuning the relative importance of volume surge and residual echo momentum
    combined_factor = SURGE_WEIGHT * rank_surge + ECHO_WEIGHT * rank_echo + ECHO_2_WEIGHT * rank_echo_2

    # Return the combined factor, which is already cross-sectionally ranked by its components
    return combined_factor