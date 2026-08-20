from __future__ import annotations
import numpy as np
import pandas as pd
from helper import EMA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack fields to enable cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure pressure: divergence of close from vwap
    # Captures intraday sell-side pressure towards the close
    pressure = (c - vwap) / (c + 1e-9)
    
    # 2. Volume-weighted return: capture liquidity-supported price moves
    # Shortened EMA window to 10 days to improve information decay matching
    vw_ret = EMA(ret * vol, 10) / (EMA(vol, 10) + 1e-9)
    
    # 3. Overnight gap: capture information diffusion across market close
    # Log return of open relative to previous close
    gap = np.log(o / prev_c.replace(0, np.nan))
    
    # 4. Cross-sectional normalization: ensure all components contribute equally
    # ZSCORE reduces bias from extreme outlier values in individual metrics
    s1 = ZSCORE(pressure)
    s2 = ZSCORE(vw_ret)
    s3 = ZSCORE(gap)
    
    # Combine components: long momentum/gap, short pressure
    # Using negative pressure because positive divergence often precedes reversal
    raw_signal = -0.5 * s1 + 0.3 * s2 + 0.2 * s3
    
    # 5. Volatility Scaling: penalize high-drawdown/high-noise names
    # Dividing by realized volatility improves consistency in performance
    vol_scale = TS_STD(raw_signal, 20)
    factor = raw_signal / (vol_scale + 1e-9)
    
    # Smoothing: reduce signal turnover (target < 86 ann)
    # EMA with 10-day span balances response speed with stability
    return EMA(factor, 10)