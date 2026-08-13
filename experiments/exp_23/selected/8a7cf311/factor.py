from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for column-wise operations
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Capture microstructure inefficiency via Price/VWAP deviation
    # Using a 20-bar decay linear average to smooth the pressure signal
    price_pressure = DECAYLINEAR(c / vw, 20)
    
    # 2. Compute residual alpha to isolate idiosyncratic skills
    # Factorizing out market beta on a 250-bar rolling window
    beta = REGBETA(ret, mkt, 250)
    residuals = ret - beta * mkt
    
    # 3. Combine signals: Price pressure weighted by stability
    # Using residual volatility to cap noisy names
    vol_cap = TS_MEAN(residuals**2, 20)**0.5
    raw_alpha = price_pressure / (vol_cap + 1e-6)
    
    # 4. Final smoothing to reduce signal turnover as suggested by insights
    # Applying rank transformation to ensure a stable cross-sectional distribution
    smooth_alpha = RANK(DECAYLINEAR(raw_alpha, 40))
    
    return smooth_alpha