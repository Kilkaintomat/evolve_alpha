from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, RANK, EMA, ZSCORE, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price components
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    prev_c = SHIFT(c, 1)
    
    # 1. Microstructure noise via normalized daily range (smoothed to reduce spikes)
    # Range is more stable than Parkinson's if averaged
    daily_range = (h - l) / (c + 1e-9)
    avg_range = EMA(daily_range, 20)
    
    # 2. Intraday gap and displacement
    gap = (o - prev_c) / (prev_c + 1e-9)
    intraday = (c - o) / (o + 1e-9)
    
    # 3. Signal construction with improved stability
    # Combining directions to capture drift, regularized by smoothed range
    raw_signal = (gap + intraday) / (avg_range + 0.01)
    
    # 4. Macro-conditioning: Multiply by USDRUB trend to introduce regime-dependence
    # This forces the factor to lean into or out of idiosyncratic moves based on FX flow
    macro_trend = DELTA(usdrub, 20)
    raw_signal = raw_signal * np.sign(macro_trend)

    # 5. Strong smoothing (60-bar) to fix high turnover behavior
    # Targeting rank_autocorr >= 0.9 to align with library standards
    smoothed = EMA(raw_signal, 60)

    # 6. Final normalization
    return ZSCORE(smoothed)