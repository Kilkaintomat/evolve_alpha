from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format (begin x secid)
    close = panel['close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # Calculate daily returns for flow analysis
    ret = close.pct_change()
    
    # Parkinson Volatility: robust measure of intraday dispersion
    # This captures volatility structure better than simple standard deviation
    log_range = (np.log(high / low)**2) / (4 * np.log(2))
    vol_parkinson = log_range.rolling(20).mean().pow(0.5)
    
    # Volume-flow anomaly: correlation between returns and volume
    # Measures if price moves are supported by institutional volume participation
    # Window of 40 bars balances responsiveness and signal persistence to minimize turnover
    flow = CORR(ret, vol, 40)
    
    # Combine flow with a volatility-normalized intensity metric
    # We divide by Parkinson vol to scale down signal in high-volatility regimes 
    # to prevent capturing idiosyncratic noise
    raw_signal = flow / (vol_parkinson + 1e-9)
    
    # Apply dual-stage smoothing to significantly reduce signal churn
    # First smoothing (40 bars) captures trend, second (20 bars) reduces noise
    # This targets the high turnover penalty (turnover_opt insight)
    smoothed = EMA(EMA(raw_signal, 40), 20)
    
    # Final cross-sectional normalization via ZSCORE
    # Essential for stable projection onto the beta-neutral subspace
    return ZSCORE(smoothed)