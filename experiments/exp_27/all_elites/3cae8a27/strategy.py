from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, ZSCORE, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primitives
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Responsive Flow Proxy: 15-day window for faster institutional signal capture
    flow = ZSCORE(CORR(ret, val, 15))

    # 2. VWAP Pressure: Microstructure friction normalized by price
    pressure = (close - vwap) / (close + 1e-9)

    # 3. Trend Quality Gate: Parkinson range volatility captures noise vs accumulation
    parkinson = (np.log(high / (low + 1e-9))**2) / (4 * np.log(2))
    noise = parkinson.rolling(20).mean()
    
    # 4. Non-linear Interaction: Pressure only counts when flow has a clear direction
    # Multiplying pressure by sign(flow) captures the reversal intensity
    raw_signal = pressure * np.sign(flow) * (1 / (noise + 1e-6))

    # 5. Dynamic Liquidity Gate: Volatility-adjusted turnover
    # Filters for persistent liquidity participation without being rigid
    liq_avg = turnover.rolling(60).mean()
    liq_gate = ZSCORE(turnover / (liq_avg + 1e-9))

    # Composite with liquidity gating
    combined = raw_signal * (0.5 + 0.5 * liq_gate)

    # 6. Temporal Smoothing: 25-bar decay to balance responsiveness vs turnover costs
    # Shorter than 40 to improve decay horizon, but managed by non-linear interaction
    smoothed = DECAYLINEAR(combined, 25)

    # Return final ZSCORE for beta-neutral projection stability
    return ZSCORE(smoothed)