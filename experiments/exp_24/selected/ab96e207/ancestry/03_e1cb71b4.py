from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap signal
    overnight_gap = ZSCORE(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))

    # 2. Corwin-Schultz Spread Proxy: Microstructure friction estimation
    # Uses the ratio of daily High/Low to estimate the bid-ask spread
    hl_ratio = (high / (low + 1e-9)).clip(1, 2)
    cs_spread = hl_ratio.rolling(20).mean() # Proxy for daily liquidity stress

    # 3. Path Quality: Parkinson-vol-normalized trend consistency
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 4. Liquidity-Conditioned Momentum
    abnormal_turnover = turnover / (turnover.rolling(20).mean() + 1e-9)
    mom_weighted = RANK((c / c.shift(60) - 1)) * RANK(abnormal_turnover) * RANK(-cs_spread)

    # 5. Adaptive Regime Filter: Improved tanh scaling for stability
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    mkt_z = (mkt_ret.rolling(60).mean() / mkt_vol).clip(-2, 2)
    regime_mask = np.tanh(mkt_z)

    # 6. Signal Synthesis: Reduced decay windows for better agility
    raw_signal = (0.35 * trend_consistency + 0.35 * RANK(mom_weighted) + 0.3 * overnight_gap)
    smoothed_signal = DECAYLINEAR(raw_signal, 120) * regime_mask
    
    # 7. Volatility adjustment: Standardized ZSCORE-based dampening instead of aggressive power
    std_adj = ret.rolling(120, min_periods=30).std() + 1e-9
    final_signal = smoothed_signal / (1.0 + ZSCORE(std_adj).clip(0, 5))
    
    return RANK(final_signal)