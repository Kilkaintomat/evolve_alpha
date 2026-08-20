from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core price/volume data
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Corwin-Schultz spread proxy: (sqrt(8)*sqrt(beta) - 3*sqrt(beta)) / (3 - 2*sqrt(2))
    # beta measures the variance of the log ratio of high/low over 2 days
    log_hl = (np.log(high) - np.log(low))**2
    beta = EMA(log_hl.rolling(2).max(), 20)
    gamma = EMA((np.log(high.rolling(2).max() / low.rolling(2).min()))**2, 20)
    spread = (np.sqrt(8 * beta) - 3 * np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma / (3 - 2 * np.sqrt(2)))
    spread = spread.clip(0, 1) # Cap spread to ignore outliers
    
    # 2. Volume-weighted Momentum: Institutional conviction filter
    vol_norm = vol / (TS_MEAN(vol, 60) + 1e-9)
    momentum = EMA(ret * vol_norm, 40)

    # 3. Microstructure reversal: price vs VWAP deviation
    micro_reversal = (close / (vwap + 1e-9)) - 1.0
    
    # 4. Volatility regime scaling: Normalize signals by recent risk
    vol_scale = 1.0 / (TS_STD(ret, 20) + 1e-9)
    
    # 5. Composite Alpha Synthesis
    # Combined signals weighted to balance momentum and microstructure friction
    # Incorporate spread to penalize high-friction regimes
    raw_signal = (0.5 * ZSCORE(momentum) - 0.5 * ZSCORE(micro_reversal)) * vol_scale * (1.0 - RANK(spread))
    
    # 6. Final output rank for beta-neutral execution
    return RANK(raw_signal)