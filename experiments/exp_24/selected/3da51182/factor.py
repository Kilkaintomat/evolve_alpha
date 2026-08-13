from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_CORR, TS_MEAN, TS_SUM, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for microstructure analysis
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Abnormal volume: proxy for institutional liquidity demand
    avg_vol = TS_MEAN(v, 60)
    abnormal_vol = v / (avg_vol + 1e-9)
    
    # 2. Price-Volume Correlation: capture short-term conviction/exhaustion
    # Correlation between return and volume indicates if moves are supported by liquidity
    pv_corr = TS_CORR(RANK(ret), RANK(v), 20)
    
    # 3. Stability filter: Parkinson volatility (High/Low range)
    # Normalize by decay-weighted range-volatility to reduce impact of daily noise spikes
    # Using LOG(H/L)^2 as per Parkinson standard, smoothed by DECAYLINEAR
    log_range_sq = np.log(h / l) ** 2
    parkinson_vol = DECAYLINEAR(log_range_sq, 40)
    vol_norm = 1.0 / (parkinson_vol + 1e-9)
    
    # Calculate raw microstructure signal
    raw_signal = RANK(abnormal_vol) * pv_corr * vol_norm
    
    # 4. Decay-based smoothing: reduce turnover regularizer penalty
    # Reduced window to 20 to improve signal responsiveness
    smoothed = DECAYLINEAR(raw_signal, 20)
    
    # 5. Return final rank-based factor
    # Rank ensures cross-sectional stability essential for the book simulator
    return RANK(smoothed)