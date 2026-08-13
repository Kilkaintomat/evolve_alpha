from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, TS_SUM

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic price and volume data from the input panel
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Parkinson Volatility: Capture intraday range information as a proxy for noise
    # Using a 40-day window to be more responsive to recent volatility regimes
    log_hl = (h / lo).apply(np.log)
    parkinson_vol = TS_SUM(log_hl**2, 40) / (4 * 40 * np.log(2))
    
    # Microstructure pressure signal calculation: reward price movement relative to full range
    # Pressure (c-lo) vs (h-c) weighted by total volume
    rng = (h - lo).replace(0.0, np.nan).fillna(method='ffill')
    pressure = (((c - lo) - (h - c)) / rng) * v
    
    # Volatility normalization via Parkinson range to standardize signal magnitude
    norm_signal = pressure / (parkinson_vol + 1e-6)
    
    # Beta calculation to target beta-residual alpha; isolate idiosyncratic components
    beta = REGBETA(panel['ret'].unstack('secid'), mkt, 252)
    beta_neutral_signal = norm_signal * (1 - beta.abs())
    
    # Cross-sectional ranking of the beta-residual microstructure signal
    ranked_signal = RANK(beta_neutral_signal)
    
    # Apply longer DECAYLINEAR smoothing (120 days) to lower turnover and regularizer impact
    # This increases signal persistence and reduces churn penalty
    return DECAYLINEAR(ranked_signal, 120)