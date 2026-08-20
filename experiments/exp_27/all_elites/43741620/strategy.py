from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, DECAYLINEAR, CORR, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format; use adj_close for return calculations
    close = panel['close'].unstack('secid')
    adj_close = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # Daily total returns
    ret = adj_close.pct_change()
    
    # Parkinson Volatility: robust measure of intraday price range
    # Using a 20-bar rolling window to normalize range-based dispersion
    log_range = (np.log(high / low)**2) / (4 * np.log(2))
    vol_parkinson = log_range.rolling(20).mean().pow(0.5)
    
    # Flow: return-volume correlation captures institutional participation
    # SIGNEDPOWER(..., 2) accentuates the impact of high-conviction correlations
    corr_flow = CORR(ret, vol, 40)
    flow_signal = SIGNEDPOWER(corr_flow, 2)
    
    # Overnight gap: measure of overnight sentiment shift
    # Helps diversify away from pure intraday flow mechanisms
    gap = (open_p / close.shift(1)) - 1
    
    # Combine flow and gap with Parkinson vol normalization
    # Added a small epsilon to denominator to maintain numerical stability
    combined = (flow_signal + ZSCORE(gap)) / (vol_parkinson + 1e-6)
    
    # DECAYLINEAR smoothing (63-bar) ensures signal persistence against the T+1 fill lag
    # while remaining more responsive than the previous double-EMA approach
    smoothed = DECAYLINEAR(combined, 63)
    
    # Final cross-sectional normalization provides the stable distribution
    # required for the beta-neutral book projection subspace
    return ZSCORE(smoothed)