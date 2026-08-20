from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Multi-Horizon Trend: 120-day trend quality
    log_range = np.log((high / (low + 1e-9)).clip(1, 5))**2
    parkinson = log_range.rolling(120).mean()
    trend_120 = RSQUARE_T(c, 120) / (parkinson + 1e-9)

    # 2. Multi-Horizon Reversal: 20-day return mean reversion
    rev_20 = -RANK(ret.rolling(20).mean())

    # 3. Robust Liquidity: Rank-based Amihud to replace exponential sensitivity
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).mean()
    liquidity = RANK(-amihud)

    # 4. Overnight Gap: Normalized signal
    prev_c = c.shift(1)
    gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.98, 1.02)))

    # 5. Macro Regime: Market volatility normalization
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    fx_vol = TS_STD(usdrub.pct_change(), 60) + 1e-9
    regime_mask = np.tanh(2.0 * mkt_ret.rolling(60).mean() / (mkt_vol + fx_vol))

    # 6. Signal Synthesis: Blending horizons for responsiveness and trend quality
    raw_signal = (0.3 * RANK(trend_120) + 
                  0.3 * rev_20 + 
                  0.2 * liquidity + 
                  0.2 * gap)

    # 7. Adaptive Smoothing: Balance churn with decay
    smoothed_signal = EMA(raw_signal, 40) * regime_mask

    # Yield the cross-sectional rank
    return RANK(smoothed_signal)