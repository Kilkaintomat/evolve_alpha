from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_STD, ZSCORE, CORR, DECAYLINEAR, SHIFT, SIGNEDPOWER, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel components for signal construction
    r = panel['ret'].unstack('secid')
    v = panel['volume'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')
    pc = SHIFT(c, 1)

    # 1. Price-Volume divergence: capture persistent trend strength
    pv_div = CORR(r, v, 60)

    # 2. Microstructure: Normalized overnight gap (volatility-adjusted)
    vol_scale = TS_STD(r, 60)
    gap = (o / pc) - 1.0
    gap_norm = gap / (vol_scale + 1e-9)

    # 3. Microstructure expansion: Amihud-like signal proxy
    # Using absolute returns divided by volume to measure liquidity cost
    amihud = (r.abs() / (v + 1e-9)).rolling(60).median()

    # 4. Macro-regime conditioning: signed trend of USDRUB
    # This modulates the strategy intensity based on prevailing currency regime
    usd_delta = (usd / SHIFT(usd, 20)) - 1.0
    
    # 5. Composite construction: combine signals with regime multiplier
    # ZSCORE keeps components comparable; SIGNEDPOWER preserves directionality
    raw_signal = (ZSCORE(pv_div) + ZSCORE(gap_norm) - ZSCORE(amihud)) * SIGNEDPOWER(usd_delta, 1)

    # 6. Temporal smoothing: DECAYLINEAR to control rank stability
    # Using a 40-day window to balance signal freshness with turnover reduction
    smoothed = DECAYLINEAR(raw_signal, 40)

    # 7. Final ranking to produce the cross-sectional factor
    return ZSCORE(smoothed)