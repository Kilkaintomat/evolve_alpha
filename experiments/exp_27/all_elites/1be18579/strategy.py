from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, ZSCORE, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives with alignment for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Residualized Institutional Flow Proxy (15-day window for responsiveness)
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret
    # Use RANK to keep signal distribution stable against outliers
    flow = RANK(CORR(resid_ret, val, 15))
    
    # 2. Intraday Microstructure: Open-to-Close return captures session friction
    intraday_p = (close - open_p) / (open_p + 1e-9)
    
    # 3. Path Quality: Volatility-adjusted price range to filter noise
    range_vol = ((high - low) / (close + 1e-9)).rolling(20).mean()
    noise_filter = 1.0 / (range_vol + 1e-9)
    
    # 4. Composite Alpha Mechanism: Non-linear interaction between Flow and Intraday Pressure
    # Captures institutional accumulation confirmed by session-specific price action
    raw_signal = (flow * intraday_p) * RANK(noise_filter)
    
    # 5. Dynamic Liquidity Gate (120-day median)
    liq_gate = RANK(turnover.rolling(120).median())
    
    # Apply gate to filter for persistent liquidity regimes
    constrained_signal = raw_signal * (0.5 + 0.5 * liq_gate)
    
    # 6. Temporal Smoothing: 30-bar decay for responsive turnover management
    smoothed = DECAYLINEAR(constrained_signal, 30)
    
    # Final ZSCORE transformation preserves relative magnitudes for projection
    return ZSCORE(smoothed)