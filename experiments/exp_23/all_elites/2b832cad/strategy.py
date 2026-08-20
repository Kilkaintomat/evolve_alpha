from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, DECAYLINEAR, ZSCORE, SHIFT, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for column-wise operations
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')

    # 1. Macro-regime filter: Sign of USDRUB trend over 20 days
    # Adapts factor direction based on FX environment to capture regime-specific alpha
    usd_trend = np.sign(usd - SHIFT(usd, 20))
    
    # 2. Parkinson Volatility: Measure of intraday range to gauge path-quality
    # More robust than return standard deviation for capturing microstructure noise
    parkinson = (np.log(h / l)**2).rolling(20).mean()

    # 3. Liquidity-adjusted Momentum
    # Using turnover (volume/shares) rather than raw volume to avoid large-cap bias
    momentum = c - c.shift(20)
    liq_adj = momentum / (turnover + 1e-9)

    # 4. Hybrid Signal Generation
    # Combine momentum, macro-bias, and volatility-scaling
    raw_signal = (liq_adj * usd_trend) / (parkinson + 1e-9)

    # 5. Smoothing and Standardization
    # DECAYLINEAR reduces churn; ZSCORE ensures stability in cross-section
    # Window set to 12 as per insight to capture faster decay without excessive costs
    smoothed = DECAYLINEAR(raw_signal, 12)
    
    return ZSCORE(smoothed)