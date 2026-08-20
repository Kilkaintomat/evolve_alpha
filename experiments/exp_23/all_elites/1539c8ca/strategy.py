from __future__ import annotations
import numpy as np
import pandas as pd
from helper import TS_MEAN, TS_STD, EMA, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core pricing and microstructure data
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: VWAP Deviation as an inefficiency proxy
    # Measures price pressure relative to volume-weighted average; 1e-8 prevents div-zero
    vwap_spread = (vw - c) / (c + 1e-8)
    
    # 2. Liquidity: Rank-based normalization to replace noisy volume ratios
    # RANK is robust to outliers compared to ratio-based volume normalization
    liquidity_rank = RANK(vol)
    signal = vwap_spread * liquidity_rank

    # 3. Mean Reversion: 30-day window to capture price drifts
    # Isolate idiosyncratic anomaly by subtracting the rolling local mean
    mean_rev = (signal - TS_MEAN(signal, 30))

    # 4. Dynamic Scaling: Adapt signal to current volatility regime
    # Normalize by 20-day volatility to ensure signal strength is regime-neutral
    volatility = TS_STD(ret, 20)
    scaled_signal = mean_rev / (volatility + 1e-8)

    # 5. Smoothing: Increased 45-day EMA to reduce churn
    # Balancing the signal horizon with the cost of turnover regularizer
    smoothed_signal = EMA(scaled_signal, 45)

    # 6. Final Neutralization: ZSCORE ensures cross-sectional consistency
    # Standardizing across the cross-section helps maintain consistent book allocation
    return ZSCORE(smoothed_signal)