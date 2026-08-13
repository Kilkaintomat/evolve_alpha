from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, CORR, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional analysis
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure: Abnormal volume to detect participation shifts
    vol_ma = TS_MEAN(v, 60)
    abnormal_vol = v / (vol_ma + 1e-9)
    
    # 2. Liquidity-Beta Mechanism: Idiosyncratic sensitivity to market liquidity
    mkt_vol = TS_MEAN(v.sum(axis=1), 60)
    market_vol_shock = v.sum(axis=1) / (mkt_vol + 1e-9)
    liq_beta = CORR(ret, market_vol_shock, 60)
    
    # 3. Overnight Alpha: Capturing gap behavior
    # Normalize overnight gaps to detect persistent overnight price discovery pressure
    gap = (o / c.shift(1)) - 1.0
    
    # 4. Volatility scaling using Parkinson range
    # Log-transform Parkinson range to stabilize volatility scale against outliers
    parkinson = np.log((h / (l + 1e-9)) + 1)
    vol_scale = parkinson.rolling(60).mean() + 1e-6
    
    # 5. Composite signal: Combine liquidity beta, abnormal volume, and gap signal
    # Add gap signal to the liquidity-beta/abnormal-volume core
    raw_signal = (liq_beta * abnormal_vol + gap) / vol_scale
    
    # 6. Apply responsive smoothing
    # Using 30-day DECAYLINEAR instead of 60-day EMA to improve recency and agility
    smoothed = DECAYLINEAR(raw_signal, 30)
    
    # Final ranking for long-only book participation
    return RANK(smoothed)