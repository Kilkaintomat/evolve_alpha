from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, TS_STD, DECAYLINEAR, ZSCORE, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format for cross-sectional operations
    # Using adj_close for return calculations to maintain consistency
    c = panel['adj_close'].unstack('secid')
    # Using turnover (volume / shares) rather than absolute volume to normalize for size
    turnover_ratio = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Calculate return momentum: 20-day trend
    momentum = c - c.shift(20)
    
    # Use turnover as a more robust liquidity proxy than raw volume
    # This prevents small caps from being unfairly penalized/overweighted
    avg_turnover = TS_MEAN(turnover_ratio, 20)
    liquidity_signal = momentum / (avg_turnover + 1e-9)
    
    # Normalize by trailing volatility to manage risk across different regimes
    volatility = TS_STD(ret, 20)
    scaled_signal = liquidity_signal / (volatility + 1e-9)
    
    # Smooth the signal using a 12-bar window to balance signal decay and turnover costs
    # Shortening this window improves responsiveness compared to the 20-bar default
    smoothed_signal = DECAYLINEAR(scaled_signal, 12)
    
    # Neutralize the signal against market returns using a rolling regression
    # This ensures the alpha is idiosyncratic and not just market beta exposure
    beta = REGBETA(smoothed_signal, mkt, 60)
    neutral_signal = smoothed_signal - (beta * mkt)
    
    # Return the Z-scored signal to enforce cross-sectional stability
    # This provides a clean ranking for the long-only book
    return ZSCORE(neutral_signal)