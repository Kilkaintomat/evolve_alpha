from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, SLOPE_T, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction for cross-sectional operations
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure: Improved illiquidity and volume anomaly
    # Captured as return-to-value friction; higher reflects impact
    illiquidity = np.abs(ret) / (v + 1e-6)
    avg_vol = TS_MEAN(v, 60)
    vol_anomaly = v / (avg_vol + 1e-6)
    
    # 2. Intraday Pressure: VWAP deviation
    # Captures price pressure at the end of the day relative to average liquidity
    vwap_dev = (c - vwap) / (vwap + 1e-6)
    
    # 3. Macro Regime: Trend identification
    # Sign of FX trend to condition the microstructure signal
    macro_trend = np.sign(SLOPE_T(usdrub, 60))
    
    # 4. Composite Signal Construction
    # Combine illiquidity, anomaly, and price pressure, conditioned by FX trend
    raw_signal = (vol_anomaly * macro_trend) / (TS_MEAN(illiquidity, 20) + 1e-6) + vwap_dev
    
    # 5. Smoothing: Increased window to 120 to dampen churn
    # DECAYLINEAR (120) forces long-term persistence in the rankings
    smoothed_signal = DECAYLINEAR(raw_signal, 120)
    
    # 6. Final Ranking: Stability for the long-only book
    # ZSCORE/RANK combination standardizes the output across the panel
    return RANK(smoothed_signal)