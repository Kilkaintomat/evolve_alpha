from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Microstructure: Parkinson-normalized intraday change
    # Measures intraday price pressure relative to range-based volatility
    parkinson_vol = (np.log(h / l + 1e-9)**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(20).mean().pow(0.5) + 1e-6
    intraday_pressure = (c - o) / vol_adj
    
    # 2. Beta Residualization: Isolate idiosyncratic skill
    # Ensure the factor signals stock-specific movement rather than market beta
    beta = REGBETA(ret, mkt, 250)
    resid = ret - beta.shift(1) * mkt
    
    # 3. Liquidity-Volume Interaction
    # Capture sensitivity of stock volume to market volume shocks
    mkt_vol = vol.mean(axis=1)
    vol_shock = vol.div(mkt_vol, axis=0)
    liq_inter = resid * vol_shock
    
    # 4. Composite signal
    # Combine microstructure pressure and idiosyncratic volume flow
    raw_signal = intraday_pressure + liq_inter
    
    # 5. Temporal smoothing & Cross-sectional stabilization
    # Use 15-bar decay to balance the information horizon and signal turnover
    smoothed = DECAYLINEAR(raw_signal, 15)
    
    # Return rank-normalized signal for beta-neutral projection compatibility
    return ZSCORE(RANK(smoothed))