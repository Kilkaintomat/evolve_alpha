from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, TS_STD, DECAYLINEAR, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking necessary price and volume metrics
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    r = panel['ret'].unstack('secid')
    
    # Capture microstructure divergence: closing price vs vwap
    # High divergence indicates potential overreaction or liquidity-induced mispricing
    divergence = (c - v) / c
    
    # Normalize by local volatility to manage signal magnitude
    # 20-bar window provides a balance between responsiveness and stability
    vol = TS_STD(r, 20)
    norm_divergence = divergence / (vol + 1e-9)
    
    # Compute trend-filter: Sign of 252-day trend to avoid counter-trending against momentum
    # This prevents the reversal signal from fighting the long-term trend
    trend_filter = SIGN(c - TS_MEAN(c, 252))
    
    # Combine into raw signal: reversal scaled by trend sign
    # Reversal strategy: sell divergence if price is above long-term trend, buy if below
    raw_signal = -1 * norm_divergence * trend_filter
    
    # Apply DECAYLINEAR smoothing to reduce high-frequency noise and turnover
    # This limits the churn penalty and improves the information horizon
    smoothed_signal = DECAYLINEAR(raw_signal, 10)
    
    # Return the ranked cross-sectional factor
    return RANK(smoothed_signal)