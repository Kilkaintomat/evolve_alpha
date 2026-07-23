from __future__ import annotations

import pandas as pd

from helper import EMA, RANK, SHIFT, REGBETA, TS_SUM, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking necessary columns for cross-sectional operations
    adj_close = panel["adj_close"].unstack("secid") # Adjusted close prices for momentum factor
    ret = panel["ret"].unstack("secid") # Daily total return
    mkt_ret = panel["mkt_ret"].groupby(level="begin").first() # IMOEX daily return (first() to get one series per day)

    # --- Tunable weights for factor combination ---
    w_momentum_factor = 0.6 # Weight for the new momentum factor
    w_residual_momentum = 0.4 # Weight for the market-residualized momentum factor

    # Factor 1: Momentum Factor (replaces VWAP Delta)
    # This factor captures price momentum by comparing longer-term returns to shorter-term returns.
    # Positive values indicate stronger recent upward price movement.
    # Sum of percentage changes over 60 days minus sum over 20 days.
    mom_long_window = 60 # Tunable long window for momentum
    mom_short_window = 20 # Tunable short window for momentum
    momentum_factor = RANK(TS_SUM(adj_close.pct_change(), mom_long_window)) - RANK(TS_SUM(adj_close.pct_change(), mom_short_window))
    
    # Factor 2: Market-Residualized Momentum
    # Make sure market returns are not zero for beta calculation
    mkt_safe = mkt_ret.replace(0, 1e-6) 
    # Calculate beta to the market using a 120-day window, making it more responsive.
    beta = REGBETA(ret, mkt_safe, 120)
    
    # Residualize daily returns by subtracting beta * market_return
    # Shift beta by 1 to prevent look-ahead bias, as beta should be known from previous day.
    residual_returns = ret - SHIFT(beta, 1).mul(mkt_ret, axis=0)

    # Calculate sum of residual returns over a 42-day window for momentum
    # This captures stock-specific momentum after removing market influence.
    residual_momentum = TS_SUM(residual_returns, 42)

    # Rank and Z-score the market-residualized momentum cross-sectionally
    # This ensures a comparable distribution across securities and better factor combination.
    factor2 = ZSCORE(RANK(residual_momentum))

    # Combine the two factors using a weighted sum
    # Blending different alpha sources can improve robustness and overall predictiveness.
    # Individual factors are ranked/Z-scored before combination.
    combined_factor = (w_momentum_factor * RANK(momentum_factor)) + (w_residual_momentum * factor2)

    # Final cross-sectional ranking to produce the alpha factor
    # Applying final Rank to ensure output is a valid cross-sectional ranking with consistent distribution.
    return RANK(combined_factor)