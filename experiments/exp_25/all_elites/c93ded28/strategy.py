from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, TS_MEAN, TS_STD, SHIFT, EMA, SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = SHIFT(close, 1)
    vwap = panel['vwap'].unstack('secid')
    vol = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure: Price-to-VWAP divergence (mean-reversion)
    pressure = (close / vwap) - 1.0
    
    # 2. Macro-conditioned tilt: Use USDRUB trend as a multiplier to adapt to regime shifts
    # Multiplier scales pressure during market stress
    macro_trend = SLOPE_T(usdrub, 20)
    pressure = pressure * macro_trend

    # 3. Intraday Gap: Averaged to isolate information asymmetry from noise
    gap = (open_p / prev_close) - 1.0
    avg_gap = EMA(gap, 5)
    
    # 4. Smoothed relative volume metric as a proxy for participation trends
    rel_vol = vol / TS_MEAN(vol, 20)
    
    # 5. Rank-based volatility scaling to prevent outlier dominance (stable across regimes)
    vol_penalty = TS_STD(close, 60) / close
    vol_weight = 1.0 / (RANK(vol_penalty) + 0.1)
    
    # 6. Composite Signal construction
    # Combining pressure, gap, and volume with rank-based weight scaling
    raw_signal = (pressure + avg_gap) * rel_vol * vol_weight
    
    # 7. Apply 60-bar EMA to force low turnover and improve persistence
    # Lower turnover improves fitness via smaller regularizer impact
    smoothed_signal = EMA(raw_signal, 60)
    
    # Final cross-sectional ranking
    return RANK(ZSCORE(smoothed_signal))