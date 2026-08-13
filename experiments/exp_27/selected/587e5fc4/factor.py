from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, TS_STD, SHIFT, TS_MEAN, EMA, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: VWAP pressure
    # Increased smoothness using EMA to reduce noise
    log_range = (np.log(high / low)**2) / (4 * np.log(2))
    vol_60 = TS_STD(close, 60) + 1e-6
    vwap_pressure = ZSCORE((close / vwap - 1) / vol_60)
    
    # 2. Overnight risk
    gap = (open_p / SHIFT(close, 1)) - 1
    gap_scaled = ZSCORE(gap / (TS_STD(gap, 60) + 1e-6))
    
    # 3. Liquidity/Microstructure: Amihud ratio (abs_ret / value_turnover)
    # Captures price sensitivity to volume; normalized to rank better
    amihud = ZSCORE(abs(ret) / (val + 1e-6))
    
    # 4. Multi-factor Alpha construction (Normalized addition)
    # Combines pressure, gap, and liquidity components using ZSCORE for balance
    raw_signal = vwap_pressure + gap_scaled - amihud

    # 5. Long-term smoothing to reduce turnover
    # EMA with span 60 provides persistence, critical for lower cost
    smoothed_signal = EMA(raw_signal, span=60)

    # 6. Rank output for beta-neutral projection
    return ZSCORE(RANK(smoothed_signal))