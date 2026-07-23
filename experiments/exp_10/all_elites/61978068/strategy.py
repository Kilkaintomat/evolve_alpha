from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, REGBETA, EMA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Define window lengths as configurable parameters
    # These can be tuned in future mutations for optimal performance
    VOLUME_SURGE_SHORT_WINDOW = 5  # Short window for volume surge, e.g., a week
    VOLUME_SURGE_LONG_WINDOW = 49  # Long window for volume surge, e.g., two months
    ECHO_MOMENTUM_SHORT_SHIFT = 126  # Shift for the short end of echo momentum (approx 6 months)
    ECHO_MOMENTUM_LONG_SHIFT = 252  # Shift for the long end of echo momentum (approx 12 months)
    BETA_WINDOW = 252  # Window for beta estimation
    LAG_BETA = 1  # Lag for applying estimated beta

    MA_FAST_WINDOW = 20 # Fast window for MA crossover momentum
    MA_SLOW_WINDOW = 60 # Slow window for MA crossover momentum

    # Weights for combining the ranked factors
    # These weights are initially set based on perceived strength and can be optimized
    SURGE_WEIGHT = 0.4  # Weight for the volume surge factor
    ECHO_WEIGHT = 0.2  # Weight for the echo momentum factor
    MA_WEIGHT = 0.4   # Weight for the MA crossover factor

    # --- Volume Surge Factor (from Parent 1) ---
    # Calculate raw volume data per security
    vol = panel["volume"].unstack("secid")
    # Calculate a volume surge signal: ratio of short-term average volume to long-term average volume
    # Higher values indicate a recent surge in volume relative to its historical baseline
    surge = TS_MEAN(vol, VOLUME_SURGE_SHORT_WINDOW) / TS_MEAN(vol, VOLUME_SURGE_LONG_WINDOW)
    # Rank the volume surge cross-sectionally to normalize and create a comparative signal
    rank_surge = RANK(surge)

    # --- Echo Momentum Factor (from Parent 1) ---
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
    echo = residual_px.shift(ECHO_MOMENTUM_SHORT_SHIFT) / residual_px.shift(ECHO_MOMENTUM_LONG_SHIFT) - 1.0
    # Rank the echo momentum cross-sectionally
    rank_echo = RANK(echo)

    # --- MA Crossover Momentum Factor (from Parent 2, with EMA enhancement) ---
    # Calculate a fast Exponential Moving Average (EMA) and a slow EMA.
    # EMA is used instead of TS_MEAN to reduce lag and improve responsiveness.
    fast_ma = EMA(px, MA_FAST_WINDOW)
    slow_ma = EMA(px, MA_SLOW_WINDOW)

    # The momentum signal is the deviation of the fast EMA from the slow EMA.
    # This provides a smoother and more reliable trend indicator.
    ma_momentum_signal = fast_ma / slow_ma - 1.0
    # Rank the MA crossover momentum cross-sectionally
    rank_ma_momentum = RANK(ma_momentum_signal)

    # --- Combined Factor ---
    # Combine the three ranked factors using a weighted sum.
    # This synthesis aims to leverage the strengths of each individual mechanism
    # (volume surge, residual momentum, and MA crossover) for a more robust prediction.
    combined_factor = (SURGE_WEIGHT * rank_surge +
                       ECHO_WEIGHT * rank_echo +
                       MA_WEIGHT * rank_ma_momentum)

    # Return the combined factor, which is already cross-sectionally ranked by its components
    return combined_factor