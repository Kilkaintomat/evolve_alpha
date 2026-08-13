from __future__ import annotations
import numpy as np
import pandas as pd
from helper import TS_MEAN, TS_STD, EMA, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and value data for microstructure analysis
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: VWAP Deviation as an inefficiency proxy
    # Deviation from VWAP captures price pressure; use value-weighting to avoid noise
    vwap_spread = (vw - c) / (c + 1e-8)
    
    # 2. Liquidity: Rank-based value normalization to dampen noise
    # Rank-transforming the value traded provides a more stable liquidity proxy than raw volume
    liquidity_weight = RANK(val)
    signal = vwap_spread * liquidity_weight

    # 3. Mean Reversion: 30-day window to capture slow-moving drifts
    # Subtract trailing mean to isolate recent price anomalies
    mean_rev = (signal - TS_MEAN(signal, 30))

    # 4. Dynamic Scaling: Adapt signal to volatility regime
    # Use 20-day volatility to normalize signal strength across market phases
    volatility = TS_STD(ret, 20)
    scaled_signal = mean_rev / (volatility + 1e-8)

    # 5. Smoothing: Apply 60-bar EMA to drastically reduce turnover
    # Increased window from 10 to 60 to prioritize low-churn signals and reduce costs
    smoothed_signal = EMA(scaled_signal, 60)

    # 6. Neutralization: Use ZSCORE to ensure cross-sectional neutrality
    # Rank-based filtering per bar to maintain consistent long-only book participation
    return ZSCORE(smoothed_signal)