from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, SIGNEDPOWER, TS_STD, TS_MEAN, TS_CORR, SIGN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack raw prices and macro context
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (high/low ratios) 
    # Measures transaction friction; higher friction often correlates with future price movement
    spread = (h / l).rolling(5).mean()
    
    # 2. Intraday Pressure: Combine VWAP-like drift with overnight gaps
    # Captured via price-volume interplay to reduce sensitivity to liquidity traps
    intraday_pressure = (c / (o.shift(1) + 1e-9)) - 1
    
    # 3. Macro Context: Condition signal by FX regime to reduce style correlation
    # USDRUB trend filters out idiosyncratic price-noise in local regimes
    fx_trend = SIGN(DELTA(usd, 60))
    
    # 4. Volatility Normalization: Dynamic adaptive scaling
    # Replacing static scaling (0.015) with trailing volatility to handle regime changes
    vol_norm = 1.0 / (TS_STD(ret, 60) + 1e-9)
    
    # 5. Combined Signal: Pressure * Spread * Vol_Norm * Macro-Filter
    # Non-linear scaling via SIGNEDPOWER for extreme volatility robustness
    raw_signal = SIGNEDPOWER(intraday_pressure * spread * fx_trend * vol_norm, 1.2)

    # 6. Smoothing: 126-bar DECAYLINEAR to ensure long-term persistence
    # Target low turnover (sub-10x) by aggressively filtering noise in rank-space
    smoothed_signal = DECAYLINEAR(raw_signal, 126)

    # Return cross-sectional rank for stable long-only book construction
    return RANK(smoothed_signal)