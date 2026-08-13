from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_STD, CORR, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core components for rank and transform operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure Alpha: Price-Volume Divergence
    # Captures liquidity leakage where price movement is not supported by volume.
    pv_corr = CORR(ret, vol, 60)

    # 2. Volatility-Adjusted Trend Persistence
    # Normalize trend by Parkinson volatility to prioritize signal quality over pure magnitude.
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(20).mean()
    trend_quality = (c / c.shift(60) - 1) / (parkinson + 1e-9)

    # 3. Market Regime Mask
    # Use volatility-normalized market trend to reduce signal during regime shifts.
    mkt_ema = EMA(mkt_ret, 20)
    mkt_vol = TS_STD(mkt_ret, 20) + 1e-9
    regime_filter = np.tanh(mkt_ema / mkt_vol)

    # 4. Signal Assembly
    # Blend microstructure anomaly with quality-filtered momentum.
    raw_signal = (0.4 * ZSCORE(pv_corr) + 0.6 * ZSCORE(trend_quality))
    
    # 5. Decay-based Smoothing
    # Use a long decay window to minimize churn and stabilize the ranking.
    smoothed = DECAYLINEAR(raw_signal, 252) * regime_filter

    # Final cross-sectional output
    return RANK(smoothed)