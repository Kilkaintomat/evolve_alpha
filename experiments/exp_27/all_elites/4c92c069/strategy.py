from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, EMA, TS_CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and context data
    close = panel['close'].unstack('secid')
    prev_c = SHIFT(close, 1)
    usd = panel['usdrub'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Macro-Conditioned Liquidity Signal
    # Use correlation between return and USDRUB as a proxy for macro-beta shifts
    # This captures idiosyncratic sensitivity to FX volatility
    macro_sens = TS_CORR(ret, usd, 60)
    
    # 2. Liquidity proxy: Relative volume intensity
    # Identifies abnormal volume anomalies without relying on price pressure
    rel_vol = vol / EMA(vol, 60)
    
    # 3. Composite Signal
    # Interaction between macro sensitivity and liquidity flow to isolate structural alpha
    raw_signal = macro_sens * rel_vol
    
    # 4. Long-window EMA (120 days)
    # Drastically reduce turnover to improve fitness via reduced penalty
    # Matches the insight on long-term alpha persistence
    smoothed = EMA(raw_signal, span=120)
    
    # 5. Final cross-sectional normalization
    # Standardize to keep projection stable in the beta-neutral engine
    return ZSCORE(RANK(smoothed))