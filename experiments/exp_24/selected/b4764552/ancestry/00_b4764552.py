from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, TS_MEAN, DECAYLINEAR, RANK, REGBETA, SIGNEDPOWER, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for efficient cross-sectional calculation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Microstructure alpha: Overnight discovery and VWAP pressure
    gap = (o - SHIFT(c, 1)) / SHIFT(c, 1)
    pressure = (c - vwap) / (c + 1e-9)

    # 2. Beta-neutral idiosyncratic return
    # Use 120-bar beta window for a better balance between adaptivity and noise suppression
    beta = REGBETA(ret, mkt_ret, 120)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 3. Volatility-based risk filter: Parkinson range volatility
    # High volatility suggests regime instability, so we downweight
    parkinson_vol = (np.log(h / (l + 1e-9))**2).rolling(20).mean()

    # 4. Standardized component interaction
    # Use SIGNEDPOWER to capture non-linear sentiment strength while remaining robust
    # We invert components with negative historical IC to align with positive alpha expectation
    s_gap = SIGNEDPOWER(ZSCORE(gap), 1.5)
    s_pres = SIGNEDPOWER(ZSCORE(pressure), 1.5)
    s_resid = SIGNEDPOWER(ZSCORE(resid_ret), 1.0)
    
    # Combined mechanism: sum idiosyncratic alpha components and filter by range risk
    raw_signal = (s_gap + s_pres + s_resid) / (parkinson_vol + 1e-9)

    # 5. Smoothing for turnover control
    # Decreased window to 45 to balance responsiveness against turnover regularizer penalty
    smoothed = DECAYLINEAR(raw_signal, 45)
    
    return RANK(smoothed)