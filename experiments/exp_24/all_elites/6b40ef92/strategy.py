from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, REGBETA, DECAYLINEAR, RSQUARE_T, EMA, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap to capture liquidity anomalies
    overnight_gap = np.log(o / (prev_c + 1e-9))
    gap_signal = ZSCORE(overnight_gap)

    # 2. Path Quality: Reactive trend consistency using 20-day Parkinson volatility
    # Extended window to 20 to reduce signal noise as per insight
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(20, min_periods=10).mean()
    trend_consistency = RSQUARE_T(c, 60) / (parkinson + 1e-9)

    # 3. Volume-Weighted Momentum: Liquidity-sensitive momentum signal
    vol_ma = vol.rolling(60).mean()
    mom_weighted = (c / c.shift(60) - 1) * ZSCORE(vol_ma)

    # 4. Adaptive Regime Filter: Market volatility-normalized signal conditioning
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * EMA(mkt_ret, 60) / mkt_vol)

    # 5. Signal Synthesis: Blending components
    raw_signal = (0.3 * ZSCORE(trend_consistency) + 0.4 * ZSCORE(mom_weighted) + 0.3 * gap_signal)

    # 6. Optimized Smoothing: Recursive persistence and volatility adjustment
    # Utilize EMA to improve signal persistence and reduce turnover cost
    persistence = EMA(raw_signal, 120)
    # Divide by 252-day return volatility to penalize high-volatility names (volatility-adjustment layer)
    ret_vol = ret.rolling(252).std() + 1e-9
    smoothed_signal = (persistence / ret_vol) * regime_mask

    # Return cross-sectional rank for long-only book participation
    return RANK(smoothed_signal)