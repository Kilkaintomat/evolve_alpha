from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, REGBETA, SHIFT, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data fields for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')

    # Parkinson range volatility as a proxy for intraday price pressure
    # More robust than simple (c-lo)/(h-lo) which is sensitive to outliers
    parkinson = (np.log(h) - np.log(lo)).rolling(21).mean()
    
    # Volume ratio to filter liquidity shocks
    vol_ratio = v / v.rolling(21, min_periods=10).mean()
    
    # Overnight gap calculation
    gap = (o - c.shift(1)) / (c.shift(1) + 1e-6)
    
    # Combine microstructure signals with sign-based weighting
    # Using rank-based interaction to dampen outliers
    combined = (parkinson * vol_ratio) - gap
    
    # Macro-regime interaction using 21-day trend to align with beta window
    # Reduced lag compared to original 252-day window
    usd_trend = (usd - SHIFT(usd, 21)) / (SHIFT(usd, 21) + 1e-6)
    macro_conditioned = combined * usd_trend
    
    # Volatility scaling to suppress exposure during high-drawdown regimes
    vol_scale = TS_STD(ret, 21)
    scaled_factor = macro_conditioned / (vol_scale + 1e-6)
    
    # Smooth the combined signal to improve persistence and reduce turnover cost
    # Window set to 21 to match trading month
    smoothed = DECAYLINEAR(scaled_factor, 21)
    
    # Beta-residualization to isolate idiosyncratic alpha
    beta = REGBETA(ret, mkt, 21)
    factor = smoothed - (beta.shift(1) * mkt)
    
    # Return normalized rank-based signal for cross-sectional stability
    return ZSCORE(factor)