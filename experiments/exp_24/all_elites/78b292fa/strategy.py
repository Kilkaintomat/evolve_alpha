from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Idiosyncratic component: residualize returns to focus on stock-specific skill
    beta = REGBETA(ret, mkt_ret, 60)
    idio_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Microstructure: Normalized overnight gap signal
    overnight_gap = ZSCORE(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))

    # 3. Path Quality: Adaptive Parkinson-vol-normalized trend consistency
    # Use 40-day window to align with observed information decay
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(40, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 40) / (parkinson + 1e-9))

    # 4. Regime Filter: Market volatility normalization
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(1.5 * mkt_ret.rolling(60).mean() / mkt_vol)

    # 5. Signal Synthesis: Combine gap, trend, and idio_ret
    # Added idiosyncratic return to capture stock-specific alpha
    raw_signal = (0.35 * trend_consistency + 0.35 * RANK(idio_ret) + 0.3 * overnight_gap)
    
    # 6. Recursive Smoothing: Long decay to reduce turnover
    smoothed_signal = (0.5 * DECAYLINEAR(raw_signal, 120) + 0.5 * DECAYLINEAR(raw_signal, 240)) * regime_mask
    
    # 7. Vol-of-Vol Dampener: Reject unstable regimes (high vol-of-vol)
    # Parkinson vol volatility captures structural shifts in the name
    vol_of_vol = parkinson.rolling(20).std() + 1e-9
    dampener = 1.0 / (1.0 + RANK(vol_of_vol))
    
    # Return final signal scaled by volatility stability
    return RANK(smoothed_signal * dampener)