from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Microstructure: Normalized overnight gap signal
    # Log-return ensures linearity; ZSCORE handles cross-sectional distribution
    overnight_gap = ZSCORE(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    # 60-day window to measure structural reliability against intra-day noise
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Liquidity: Abnormal turnover to capture institutional flow shocks
    # Abnormal turnover is more persistent than raw volume as a liquidity proxy
    abnormal_turnover = turnover / (TS_MEAN(turnover, 60) + 1e-9)
    
    # 4. Adaptive Regime Filter: Market volatility-normalized conditioning
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * mkt_ret.rolling(60).mean() / mkt_vol)

    # 5. Signal Synthesis: Weighted combination of structural and liquidity signals
    raw_signal = (0.4 * trend_consistency + 0.3 * RANK(abnormal_turnover) + 0.3 * overnight_gap)
    
    # 6. Recursive Smoothing: DECAYLINEAR provides persistence while remaining responsive
    # Extended windows (360/720) target the 10x turnover goal without killing responsiveness
    smoothed_signal = (0.6 * DECAYLINEAR(raw_signal, 360) + 0.4 * DECAYLINEAR(raw_signal, 720)) * regime_mask
    
    # 7. Volatility adjustment: Non-linear tail-risk suppression
    # SIGNEDPOWER(vol, 0.5) effectively penalizes high-variance names without zeroing them
    fast_vol = TS_STD(ret, 20) + 1e-9
    slow_vol = ret.rolling(252, min_periods=60).std() + 1e-9
    final_signal = smoothed_signal / (np.sqrt(fast_vol * 0.5 + slow_vol * 0.5))
    
    # Return cross-sectional rank for stable long-only book participation
    return RANK(final_signal)