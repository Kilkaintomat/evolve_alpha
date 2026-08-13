from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, TS_STD, RANK, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and market context data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    c_shifted = c.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Volume-Weighted Overnight Gap
    # Normalize volume to identify abnormal trading intensity
    vol_ma = v.rolling(20).mean()
    rel_vol = v / (vol_ma + 1e-6)
    # Overnight gap conditioned by relative volume to filter noise
    gap = (o / c_shifted - 1) * rel_vol
    fast_signal = gap.rolling(10).mean()
    
    # 2. Beta-neutral residual return for structural momentum
    # Isolate idiosyncratic alpha by removing market-beta-weighted returns
    beta = REGBETA(ret, mkt, 252)
    resid_ret = ret - beta.shift(1) * mkt
    
    # 3. Trend signal: Reduced decay-weighted residual momentum (40-day window)
    # Shorter window to increase responsiveness to regime shifts
    trend_signal = DECAYLINEAR(resid_ret, 40)
    
    # 4. Integrate signals: Combine short-term tactical and longer-term structural
    raw_signal = fast_signal + trend_signal
    
    # 5. Regime-aware scaling: Use EMA-based volatility to improve adaptability
    # This replaces the static rolling window to react faster to sudden volatility spikes
    vol_adj = EMA(ret.abs(), 20)
    scaled_signal = raw_signal / (vol_adj + 1e-6)
    
    # 6. Final cross-sectional normalization
    # ZSCORE ensures robust output for the long-only book, preserving relative differences
    final_factor = ZSCORE(scaled_signal)
    
    return final_factor