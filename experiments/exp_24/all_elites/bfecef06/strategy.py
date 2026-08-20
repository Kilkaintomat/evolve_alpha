from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs to wide format (begin x secid)
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    # Use ruble turnover as a proxy for liquidity
    value = panel['value'].unstack('secid')

    # 1. Microstructure: Amihud-lite liquidity proxy
    # Ratio of daily return magnitude to ruble volume captures price impact sensitivity
    amihud = np.abs(ret) / (value + 1e-6)
    
    # 2. Risk Adjustment: Parkinson volatility normalization
    # Normalizing by log-range volatility prevents high-vol stocks from dominating signal magnitude
    parkinson_vol = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()
    
    # 3. Alpha Assembly: Liquidity-conditioned signal
    # Inverting the signal targets names with high price impact (liquidity-strained) which often mean-revert
    raw_signal = -1.0 * amihud / (parkinson_vol + 1e-6)

    # 4. Smoothing: DECAYLINEAR(60) to manage churn
    # Shift from EMA(10) to a longer-window linear decay reduces turnover penalty effectively
    smoothed_signal = DECAYLINEAR(raw_signal, 60)

    # Cross-sectional rank for long-only book participation
    return RANK(smoothed_signal)