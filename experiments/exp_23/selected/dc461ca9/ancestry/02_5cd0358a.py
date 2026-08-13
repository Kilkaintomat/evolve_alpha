from __future__ import annotations
import numpy as np
import pandas as pd
from helper import TS_MEAN, EMA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs to perform cross-sectional calculations
    c = panel['close'].unstack('secid')
    adj_c = panel['adj_close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure: VWAP deviation as an inefficiency proxy
    # Measures intraday price pressure; 1e-8 prevents division errors
    vwap_spread = (vw - c) / (c + 1e-8)
    
    # 2. Amihud Liquidity Proxy: Capture microstructure friction
    # Higher values indicate illiquidity relative to return magnitude; log1p stabilizes scaling
    abs_ret = ret.abs()
    amihud = abs_ret / (vol + 1e-8)
    liq_proxy = np.log1p(RANK(amihud))
    
    # 3. Dynamic Scaling: Use 20-day rolling turnover ratio to weight the influence of the spread
    # Helps capture regime-specific liquidity-driven price moves
    vol_norm = vol / TS_MEAN(vol, 60)
    signal = vwap_spread * liq_proxy * np.log1p(vol_norm)

    # 4. Short-term Mean Reversion: 21-day window (approx 1 trading month)
    # Captures mean-reverting anomalies faster than the previous 63-day window
    mean_rev = signal - signal.rolling(21).mean()

    # 5. Smoothing: 25-day EMA to balance signal churn and responsiveness
    # Reduces turnover while keeping the signal relevant for the current market phase
    smoothed_signal = EMA(mean_rev, 25)

    # 6. Final Ranking: Cross-sectional rank ensures market-neutrality and boundedness
    # Stabilizes the input for the long-only book simulator
    return RANK(smoothed_signal)