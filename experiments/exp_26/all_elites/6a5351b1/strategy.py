from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, LOG, TS_MEAN, TS_STD, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for vectorized cross-sectional computation
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Overnight Gap with Logarithmic Volume-Conviction
    # Reduce extreme volume impact using log-scaling
    vol_mean = TS_MEAN(volume, 60)
    gap = LOG(open_px / close.shift(1).replace(0, np.nan))
    gap_conviction = gap * np.log(volume / (vol_mean + 1e-9) + 1.0)
    # Extended EMA window to 90 to improve signal stability and lower turnover
    gap_signal = EMA(gap_conviction, 90)
    
    # 2. Intraday VWAP Momentum component
    # Captures institutional pressure relative to VWAP
    rel_pressure = (close / (vwap + 1e-9)) - 1.0
    vwap_momentum = EMA(rel_pressure * volume, 60)
    
    # 3. Microstructure friction estimator (Corwin-Schultz)
    # Uses 252-day EMA for spread normalization to ensure regime-stability
    ratio = (LOG(high / low))**2
    beta = ratio.rolling(2).max().rolling(20).mean()
    gamma = (LOG(high.rolling(2).max() / low.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma / (3 - 2 * np.sqrt(2)))
    spread_signal = spread / (EMA(spread, 252) + 1e-9)
    
    # 4. Composite Alpha with 60-day Volatility Scaling
    # Longer-term risk measure avoids transient volatility spikes
    vol_scaling = 1.0 / (TS_STD(ret, 60) + 1e-9)
    raw_signal = (0.5 * gap_signal + 0.5 * vwap_momentum) * spread_signal * vol_scaling
    
    # 5. Final normalization ensures consistency
    return ZSCORE(raw_signal)