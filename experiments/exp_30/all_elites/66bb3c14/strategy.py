from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Calculate normalized overnight return (gap / 20-day standard deviation)
    # This prevents noise-dominated signals in low-liquidity stocks
    gap = (o / SHIFT(c, 1)) - 1
    gap_vol = TS_STD(gap, 20)
    norm_gap = gap / (gap_vol + 1e-9)
    
    # Calculate abnormal volume to identify liquidity exhaustion/institutional entry
    # Comparing daily turnover to the 60-day moving average
    abnormal_vol = turnover / (TS_MEAN(turnover, 60) + 1e-9)
    
    # Interaction term: normalized gap scaled by abnormal volume
    # We target mean reversion in high-liquidity shock regimes
    raw_signal = -1.0 * norm_gap * abnormal_vol
    
    # Apply shorter DECAYLINEAR (20) to capture alpha before it dissipates
    # The previous 90-bar smoothing was too slow for an intraday-scale signal
    smoothed_signal = DECAYLINEAR(raw_signal, 20)
    
    # Final cross-sectional ranking to ensure neutrality across the liquid universe
    return ZSCORE(smoothed_signal)