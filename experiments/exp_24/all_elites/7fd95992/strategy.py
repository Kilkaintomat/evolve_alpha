from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap signal
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency (stable trend measure)
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Liquidity: Abnormal turnover ratio to capture institutional flows
    vol_med = vol.rolling(60).median() + 1e-9
    abnormal_vol = RANK(vol / vol_med)

    # 4. Regime Filter: EMA-smoothed market momentum to stabilize signal activation
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    mkt_mom = mkt_ret.rolling(20).mean()
    regime_mask = EMA((mkt_mom / mkt_vol).clip(-2, 2) / 2.0, 20)

    # 5. Signal Synthesis: Combined trend, gap, and liquidity
    raw_signal = (0.4 * trend_consistency + 0.3 * overnight_gap + 0.3 * abnormal_vol)

    # 6. Optimized Smoothing: Blend two windows to balance reaction time and turnover costs
    sig_fast = DECAYLINEAR(raw_signal, 40)
    sig_slow = DECAYLINEAR(raw_signal, 120)
    smoothed_signal = (0.6 * sig_fast + 0.4 * sig_slow) * regime_mask

    # Final cross-sectional rank for orderly long-only book participation
    return RANK(smoothed_signal)