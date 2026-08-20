from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, TS_STD, EMA, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract data
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: VWAP Deviation
    # Capture intraday inefficiency as price deviation from volume-weighted average price
    vwap_spread = (vw - c) / (c + 1e-8)
    
    # 2. Liquidity: Use Rank-based volume to normalize
    # RANK is more robust to extreme volume spikes than raw volume ratios
    liq_norm = RANK(vol)
    signal_base = vwap_spread * liq_norm

    # 3. Mean Reversion: 30-bar drift
    # Isolate short-term price pressure anomalies
    mean_rev = (signal_base - TS_MEAN(signal_base, 30))

    # 4. Trend Component: Add long-term momentum to balance mean reversion
    # This helps in trending regimes and improves Sharpe/Martin ratio stability
    trend = c / c.shift(100) - 1
    combined_signal = mean_rev + trend

    # 5. Dynamic Scaling: Adapt to current volatility
    # Normalize by trailing 20-day standard deviation
    volatility = TS_STD(ret, 20)
    scaled_signal = combined_signal / (volatility + 1e-8)

    # 6. Smoothing: Increase window to 60 to stabilize turnover
    # Moving from 10 to 60 reduces annual churn significantly, keeping penalty low
    smoothed_signal = EMA(scaled_signal, 60)

    # 7. Final cross-sectional output
    # Ensure market neutrality and robust ranking per bar
    return ZSCORE(smoothed_signal)