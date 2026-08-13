from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, REGBETA, DECAYLINEAR, RSQUARE_T, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs to wide format (begin x secid)
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Amihud-based liquidity risk (res_ret / volume) to capture liquidity-driven leakage
    beta = REGBETA(ret, mkt_ret, 60) # Use 60-day window for more stable beta estimation
    res_ret = ret - beta.shift(1) * mkt_ret
    amihud = res_ret / (vol + 1e-9)

    # 2. Path Quality: Reactive Parkinson volatility (20-day) to capture recent trends
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(20, min_periods=5).mean()
    trend_consistency = RSQUARE_T(c, 60) / (parkinson + 1e-9)

    # 3. Volume-Weighted Momentum: Captures liquidity-sensitive trends
    mom = (c / c.shift(60) - 1)
    mom_weighted = mom * ZSCORE(vol.rolling(60).mean())

    # 4. Regime Mask: Market-volatility filtering using tanh on normalized market return
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * EMA(mkt_ret, 60) / mkt_vol)

    # 5. Signal Synthesis: Focus on microstructure and trend persistence
    # Increased weights on amihud and trend_consistency to improve RankIC
    raw_signal = (0.4 * ZSCORE(amihud) + 0.4 * ZSCORE(trend_consistency) + 0.2 * ZSCORE(mom_weighted))

    # 6. Optimized Smoothing: 252-bar DECAYLINEAR window filters noise to curb annual signal turnover
    # Longer windows stabilize rankings and reduce turnover penalty
    smoothed_signal = DECAYLINEAR(raw_signal, 252) * regime_mask

    # Rank final cross-sectional output
    return RANK(smoothed_signal)