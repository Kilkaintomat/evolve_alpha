from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, SHIFT, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Microstructure pressure: daily price deviation from VWAP
    # Captured as mean-reversion pressure: (close/vwap) - 1
    pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 2. Relative Strength: 20-day return momentum
    # Provides directional trending information missing in the original factor
    momentum = (close / SHIFT(close, 20)) - 1.0
    
    # 3. Liquidity weighting: abnormal turnover relative to 60-day median
    # Filters high-conviction liquidity movements from noise
    adv60 = TS_MEAN(turnover, 60)
    liq_weight = turnover / (adv60 + 1e-9)
    
    # 4. Macro-conditioning: Z-scaled regime filter using USDRUB trend
    # SIGNEDPOWER(x, 0.5) creates a non-linear responsive filter for regime shifts
    fx_trend = usdrub - SHIFT(usdrub, 60)
    macro_regime = SIGNEDPOWER(fx_trend, 0.5)
    
    # 5. Composite signal: integrate pressure, momentum, and liquidity
    # Multiplicative interaction identifies stocks where pressure and trend align under high liquidity
    raw_signal = (pressure * momentum * liq_weight) * macro_regime
    
    # 6. Smoothing via DECAYLINEAR to maintain low churn (target <10x turnover)
    # 60-bar window provides stable autocorrelation while tracking recent regime pivots
    smoothed_signal = DECAYLINEAR(raw_signal, 60)
    
    # 7. Final RANK cross-sectional transformation delivers a standardized alpha
    return RANK(smoothed_signal)