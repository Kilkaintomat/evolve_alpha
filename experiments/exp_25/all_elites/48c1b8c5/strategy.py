from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_CORR, SHIFT, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and context data extraction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Parkinson Range for dynamic volatility normalization
    # (h-l) is a robust intraday volatility proxy; adds epsilon for stability
    vol_norm = (h - l) + 1e-9
    
    # Intraday Pressure: Price relative to VWAP, adjusted for daily volatility
    intraday_pressure = (c - vwap) / vol_norm
    
    # Overnight Gap: Close-to-Open return, Z-scored for cross-sectional parity
    c_prev = SHIFT(c, 1)
    overnight_gap = (o - c_prev) / (c_prev + 1e-9)
    
    # Directional Conviction: Volume-price correlation identifies high-conviction moves
    # 20-bar window provides sufficient sample size for correlation stability
    conviction = TS_CORR(ret, v, 20)
    
    # Signal Fusion: Combine pressure and gap, both Z-scored to normalize impact
    # Multiplied by conviction to ensure only validated moves enter the rank
    raw_signal = (ZSCORE(intraday_pressure) + ZSCORE(overnight_gap)) * conviction
    
    # Smoothing: 50-bar EMA balances responsiveness with turnover reduction
    # Lower churn stabilizes rank and mitigates turnover penalty (fitness regulator)
    smoothed_alpha = EMA(raw_signal, 50)
    
    # Final cross-sectional ranking
    # Forces a consistent relative performance order suitable for long-only book
    return RANK(smoothed_alpha)