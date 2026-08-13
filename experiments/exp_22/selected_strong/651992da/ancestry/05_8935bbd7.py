from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, SHIFT, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primitive data for signal construction
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    vol = panel['volume'].unstack('secid').replace(0, 1e-6)

    # 1. Momentum: 60-day price change, liquidity-adjusted using RANK to avoid outliers
    # Using 1/RANK(val) ensures that liquid stocks are not penalized by raw value scaling
    mom = (adj_c - SHIFT(adj_c, 60)) / (RANK(val) + 1e-6)

    # 2. Liquidity Anomaly: Volume relative to its 60-day trend
    # Captured as a ratio to identify sudden shocks in demand
    vol_anomaly = np.log1p(vol) / EMA(np.log1p(vol), 60)

    # 3. Risk Filter: ZSCORE-normalized Parkinson volatility
    # Ensures scale-invariance and consistent cross-sectional risk weighting
    parkinson_vol = ZSCORE(np.log(h / l)**2)

    # 4. Overnight Gap: Sentiment signal to capture idiosyncratic overnight returns
    gap = (o / SHIFT(c, 1)) - 1.0

    # 5. Composite signal: Combine components using rank-based interaction
    # This balances momentum, liquidity demand, and overnight dynamics, penalizing high-risk volatility
    raw_signal = RANK(mom) + RANK(vol_anomaly) + RANK(gap) - RANK(parkinson_vol)
    
    # 6. Apply tighter smoothing (10-bar EMA) to reduce decay lag and turnover
    # Shorter window improves responsiveness to short-term market regimes
    return EMA(raw_signal, 10)