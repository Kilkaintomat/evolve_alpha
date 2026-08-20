from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, REGBETA, DECAYLINEAR, RSQUARE_T, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack pricing and volume inputs to wide format for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Idiosyncratic Risk Component: 60-day beta-neutral returns for better reactivity
    beta = REGBETA(ret, mkt_ret, 60)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Path Quality: Trend persistence normalized by Parkinson volatility (60-day window)
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60).mean()
    trend_consistency = RSQUARE_T(c, 60) / (parkinson + 1e-9)

    # 3. Volume-Weighted Momentum: Captures liquidity-sensitive trends
    mom_weighted = (c / c.shift(60) - 1.0) * ZSCORE(vol.rolling(60).mean())

    # 4. Overnight Gap: Volume-adjusted overnight price gap to capture liquidity patterns
    vol_avg = vol.rolling(60).mean() + 1e-9
    gap = np.log(o / (c.shift(1) + 1e-9)) * np.log(1.0 + (vol / vol_avg))

    # 5. Regime Mask: Volatility-normalized market trend mask
    mkt_ema = EMA(mkt_ret, 60)
    regime_mask = np.tanh(2.0 * mkt_ema)

    # 6. Signal Synthesis: Balanced ensemble of structural and liquidity signals
    raw_signal = (0.35 * ZSCORE(trend_consistency) + 
                  0.25 * ZSCORE(mom_weighted) + 
                  0.20 * ZSCORE(idiosyncratic_ret) + 
                  0.20 * ZSCORE(gap))

    # 7. Optimized Smoothing: Reduced 90-day window to control turnover while keeping signal stable
    smoothed_signal = DECAYLINEAR(raw_signal, 90) * regime_mask

    # Return final cross-sectional rank
    return RANK(smoothed_signal)