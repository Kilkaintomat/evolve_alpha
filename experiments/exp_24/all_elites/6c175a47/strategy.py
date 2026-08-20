from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap signal
    overnight_gap = ZSCORE(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Parkinson volatility normalized trend persistence
    # Using a 60-day window to balance structural reliability against intra-day noise
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Momentum: Rank-normalized volume-weighted returns
    vol_ma = vol.rolling(60).mean()
    mom_weighted = RANK((c / c.shift(60) - 1)) * RANK(vol_ma)

    # 4. Adaptive Regime Filter: Market volatility-normalized conditioning
    # Extended window to 120 days to reduce sensitivity and improve signal persistence
    mkt_vol = TS_STD(mkt_ret, 120) + 1e-9
    regime_mask = np.tanh(3.0 * mkt_ret.rolling(120).mean() / mkt_vol)

    # 5. Signal Synthesis: Weighted combination
    raw_signal = (0.4 * trend_consistency + 0.3 * RANK(mom_weighted) + 0.3 * overnight_gap)

    # 6. Recursive Smoothing: DECAYLINEAR for structural persistence and turnover control
    smoothed_signal = (0.5 * DECAYLINEAR(raw_signal, 180) + 0.5 * DECAYLINEAR(raw_signal, 360)) * regime_mask

    # 7. Non-linear Volatility Adjustment: SIGNEDPOWER suppresses high-risk/lottery names
    # Using power transform on relative volatility to penalize extreme tails more aggressively
    std_long = ret.rolling(252, min_periods=60).std() + 1e-9
    vol_penalty = SIGNEDPOWER(RANK(std_long), 2.0)
    final_signal = smoothed_signal / (1.0 + vol_penalty)

    # Return final rank
    return RANK(final_signal)