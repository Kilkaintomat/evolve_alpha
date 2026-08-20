from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, DECAYLINEAR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Use adj_close to avoid dividend/split noise (improves robustness)
    adj_c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # 60-day trend speed: price change over the window
    # Normalized by adj_close to ensure scale-invariance
    ret_trend = (adj_c - adj_c.shift(60)) / adj_c.shift(60)
    
    # Abnormal volume: current relative to 60-day trend
    # Captures institutional interest versus liquidity noise
    v_med = TS_MEAN(v, 60)
    abnormal_v = v / v_med.replace(0.0, np.nan)
    
    # Microstructure spread proxy: range normalized by price
    # High range/price indicates illiquidity/noise; we divide by this to penalize
    spread_proxy = (h - l) / adj_c
    avg_spread = EMA(spread_proxy, 60)
    
    # Combine: modulate trend by abnormal volume and penalize by spread
    # Using rank-based normalization per bar ensures cross-sectional stability
    signal = (ret_trend * abnormal_v) / (avg_spread + 1e-6)
    
    # Final cross-sectional rank and smoothing for turnover reduction
    # DECAYLINEAR(60) forces a longer-term informational focus
    factor = RANK(signal)
    return DECAYLINEAR(factor, 60)