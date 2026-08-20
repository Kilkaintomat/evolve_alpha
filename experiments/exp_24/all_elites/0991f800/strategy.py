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
    # Captures mean-reversion in opening gaps
    overnight_gap = ZSCORE(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    # Extended window to 60 for structural stability
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Volume-Weighted Momentum: Rank-normalized to suppress outlier influence
    vol_ma = vol.rolling(60).mean()
    mom_weighted = RANK((c / c.shift(60) - 1)) * RANK(vol_ma)
    
    # 4. Adaptive Regime Filter: Market volatility-normalized conditioning
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * mkt_ret.rolling(60).mean() / mkt_vol)

    # 5. Signal Synthesis: Combining trend, gap, and volume signals
    # Isolate gap leg to maintain independent informational contribution
    raw_signal = (0.35 * trend_consistency + 0.30 * RANK(mom_weighted) + 0.35 * overnight_gap)
    
    # 6. Recursive Smoothing: Increased windows to 180/360 to force lower turnover
    # This pushes autocorrelation toward the 0.9 target
    smoothed_signal = (0.6 * DECAYLINEAR(raw_signal, 180) + 0.4 * DECAYLINEAR(raw_signal, 360)) * regime_mask
    
    # 7. Fast Volatility adjustment: Final tail-risk management
    # Use 20-bar std to penalize sudden spikes immediately and improve Martin_recency
    std_adj = ret.rolling(20, min_periods=10).std() + 1e-9
    final_signal = smoothed_signal / std_adj
    
    # Return cross-sectional rank for long-only book participation
    return RANK(final_signal)