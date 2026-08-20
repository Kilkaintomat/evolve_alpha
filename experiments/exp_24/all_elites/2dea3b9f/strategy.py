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

    # 2. Path Quality: Reactive trend consistency using 10-day Parkinson volatility
    # 10-day window allows for faster detection of regime change
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(10, min_periods=5).mean()
    trend_consistency = RSQUARE_T(c, 60) / (parkinson + 1e-9)

    # 3. Volume-Weighted Momentum: Liquidity-sensitive momentum signal
    vol_ma = vol.rolling(60).mean()
    mom_weighted = (c / c.shift(60) - 1) * ZSCORE(vol_ma)
    
    # 4. Adaptive Regime Filter: Market volatility-normalized signal conditioning
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * EMA(mkt_ret, 60) / mkt_vol)

    # 5. Signal Synthesis: Blending components with higher weight on liquidity/momentum
    # Reduced trend weight to accommodate the new gap signal and lower overall turnover
    raw_signal = (0.3 * ZSCORE(trend_consistency) + 0.4 * ZSCORE(mom_weighted) + 0.3 * gap_signal)
    
    # 6. Optimized Smoothing: 252-day DECAYLINEAR to stabilize signals and reduce turnover-related regularizer penalty
    smoothed_signal = DECAYLINEAR(raw_signal, 252) * regime_mask
    
    # Return cross-sectional rank for long-only book participation
    return RANK(smoothed_signal)