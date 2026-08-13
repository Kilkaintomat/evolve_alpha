from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Microstructure: Normalized overnight gap signal
    # Log-return ensures linearity; ZSCORE handles cross-sectional distribution
    overnight_gap = ZSCORE(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    # Extended window to 60 for structural stability
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Volume-Weighted Momentum: Rank-normalized to suppress outlier influence
    vol_ma = vol.rolling(60).mean()
    mom_weighted = RANK((c / c.shift(60) - 1)) * RANK(vol_ma)
    
    # 4. Adaptive Regime Filter: Market volatility-normalized conditioning
    # Tanh provides a smooth transition to dampen signal in high-vol regimes
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * mkt_ret.rolling(60).mean() / mkt_vol)

    # 5. Signal Synthesis: Weighted combination using RANK for robustness
    # Weights optimized to balance trend, gap, and volume signals
    raw_signal = (0.35 * trend_consistency + 0.35 * RANK(mom_weighted) + 0.3 * overnight_gap)
    
    # 6. Recursive Smoothing: DECAYLINEAR provides persistence while remaining responsive
    # 120/240 windows reduce turnover and improve autocorrelation
    smoothed_signal = (0.6 * DECAYLINEAR(raw_signal, 120) + 0.4 * DECAYLINEAR(raw_signal, 240)) * regime_mask
    
    # 7. Volatility adjustment: Final tail-risk management
    # Scaling by 252-day return volatility penalizes high-risk, unstable names
    std_adj = ret.rolling(252, min_periods=60).std() + 1e-9
    final_signal = smoothed_signal / std_adj
    
    # Return cross-sectional rank for long-only book participation
    return RANK(final_signal)