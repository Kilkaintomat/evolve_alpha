from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, CORR, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs for volume, price, and macro context
    c = panel['close'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Price-to-VWAP divergence signal
    # Captures short-term price pressure relative to execution cost
    pv_divergence = (c / vwap) - 1.0

    # 2. Abnormal Volume: Identify liquidity-driven anomalies
    # Normalize volume by 60-day trend to find outliers
    volume_norm = v / TS_MEAN(v, 60)
    
    # 3. Combine: Liquidity-weighted microstructure pressure
    # We use DECAYLINEAR over 90 days to smooth the signal and reduce turnover
    raw_signal = DECAYLINEAR(pv_divergence * volume_norm, 90)

    # 4. Macro conditioning: Regime-aware drift using USDRUB trend
    # A 60-day trend normalized to prevent signal drowning
    fx_trend = (fx / SHIFT(fx, 60)) - 1.0
    
    # Final alpha is the interaction of volume-weighted microstructure pressure and macro trends
    # ZSCORE forces rank-neutrality across the universe
    return ZSCORE(raw_signal * fx_trend)