from __future__ import annotations
import pandas as pd
from helper import RANK, TS_CORR, DECAYLINEAR, TS_STD, TS_MEAN, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack raw components for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Abnormal volume: liquidity spikes relative to 60-bar mean
    # Captures significant institutional flow departures from the recent norm
    abnormal_vol = v / (TS_MEAN(v, 60) + 1e-9)
    
    # 2. Price-Volume correlation: flow-driven trend identifier
    # Persistent PV trends indicate structural institutional accumulation/distribution
    pv_corr = TS_CORR(RANK(ret), RANK(v), 60)
    
    # 3. Parkinson range volatility: proxy for microstructure noise quality
    # Parkinson range (High/Low) provides a more stable intraday volatility estimate
    parkinson_vol = (h / l).rolling(20).mean()
    
    # 4. Beta-neutral residual return: isolate idiosyncratic performance
    # Ensures the signal focuses on stock-specific alpha rather than market direction
    beta = REGBETA(ret, mkt, 250)
    resid_ret = ret - beta.shift(1) * mkt
    
    # 5. Composite signal: interaction of liquidity, flow, and idiosyncratic performance
    # Normalized by Parkinson range to de-weight high-noise/high-uncertainty stocks
    raw_signal = (RANK(abnormal_vol) * pv_corr * RANK(resid_ret)) / (parkinson_vol + 1e-9)
    
    # 6. Smoothing: DECAYLINEAR(30) to improve rank stability and reduce churn
    # Decreasing turnover reduces the regularizer penalty and improves fitness durability
    smoothed_signal = DECAYLINEAR(raw_signal, 30)
    
    # Return the cross-sectional rank of the smoothed microstructure signal
    return RANK(smoothed_signal)