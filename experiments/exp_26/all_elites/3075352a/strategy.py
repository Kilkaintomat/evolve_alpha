from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for daily calculations
    adj_close = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    
    # 1. Short-term Microstructure: 5-day return reversal
    # Captures mean reversion in liquid assets over short horizons
    fast_reversal = -1.0 * RANK(ret.rolling(5).mean())
    
    # 2. Liquidity Flow Pressure: Amihud-lite proxy
    # Measures cost of moving price; helps decouple from pure trend strategies
    amihud = RANK((ret.abs() / (value + 1e-9)).rolling(20).median())
    
    # 3. Intermediate Trend: Volatility-adjusted return (60d)
    # Normalizing by 60d volatility provides a stable trend estimate
    ret60 = adj_close / adj_close.shift(60) - 1.0
    vol_adj_mom = RANK(ret60 / (TS_STD(ret60, 60) + 1e-9))
    
    # 4. Composite Signal Construction
    # Weighted blend creates a balanced signal that addresses both momentum and reversal needs
    raw_signal = (0.4 * fast_reversal) + (0.3 * amihud) + (0.3 * vol_adj_mom)
    
    # 5. Smoothing with DECAYLINEAR
    # 20-day window balances responsiveness with reasonable turnover targets
    smoothed_signal = DECAYLINEAR(raw_signal, 20)
    
    # Final cross-sectional ranking
    return RANK(smoothed_signal)