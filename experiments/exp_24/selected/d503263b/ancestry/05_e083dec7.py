from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, RSQUARE_T, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure: Normalized overnight gap signal
    # Log-return ensures linearity; RANK handles cross-sectional robustness better than ZSCORE here
    overnight_gap = RANK(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    # Extended window to 60 for structural stability
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Fast Volatility Dampener
    # 20-day realized volatility used to penalize sudden instability immediately
    realized_vol = ret.rolling(20, min_periods=5).std() + 1e-9
    vol_dampener = 1.0 / (1.0 + RANK(realized_vol))

    # 4. Adaptive Regime Filter: Market volatility-normalized conditioning
    # Tanh provides a smooth transition to dampen signal in high-vol regimes
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * mkt_ret.rolling(60).mean() / mkt_vol)

    # 5. Signal Synthesis: Weighted combination using RANK for robustness
    raw_signal = (0.5 * trend_consistency + 0.5 * overnight_gap) * vol_dampener
    
    # 6. Recursive Smoothing: DECAYLINEAR provides persistence while remaining responsive
    # Using 240/480 bars to aggressively lower annual turnover and improve autocorrelation
    smoothed_signal = (0.5 * DECAYLINEAR(raw_signal, 240) + 0.5 * DECAYLINEAR(raw_signal, 480)) * regime_mask
    
    # 7. Final cross-sectional rank for orderly long-only book participation
    return RANK(smoothed_signal)