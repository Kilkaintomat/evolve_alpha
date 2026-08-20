from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Microstructure: Overnight gap signal
    # Captured as log-return to maintain linearity; ZSCORE facilitates cross-sectional comparison
    overnight_gap = ZSCORE(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    # 60-day window balances stability and responsiveness
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Volume-Weighted Momentum: Rank-normalized to suppress outliers
    vol_ma = vol.rolling(60).mean()
    mom_weighted = RANK((c / c.shift(60) - 1)) * RANK(vol_ma)
    
    # 4. Adaptive Regime Filter: Market volatility-normalized conditioning
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * mkt_ret.rolling(60).mean() / mkt_vol)

    # 5. Signal Synthesis: Decoupled combination
    # Separation prevents the fast gap signal from being washed out by slower trends
    raw_signal = 0.4 * trend_consistency + 0.3 * RANK(mom_weighted) + 0.3 * overnight_gap
    
    # 6. Recursive Smoothing: DECAYLINEAR forces structural persistence
    # 120/240 windows reduce noise and enforce sub-10x turnover targets
    smoothed_signal = (0.6 * DECAYLINEAR(raw_signal, 120) + 0.4 * DECAYLINEAR(raw_signal, 240)) * regime_mask
    
    # 7. Volatility adjustment: Dual-layer risk management
    # Include 20-day realized vol to penalize spikes immediately, 252-day for long-term risk
    fast_vol = TS_STD(ret, 20) + 1e-9
    slow_vol = ret.rolling(252, min_periods=60).std() + 1e-9
    final_signal = smoothed_signal / (fast_vol * 0.5 + slow_vol * 0.5)
    
    # Return cross-sectional rank for long-only book participation
    return RANK(final_signal)