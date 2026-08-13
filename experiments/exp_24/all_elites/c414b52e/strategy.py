from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: Overnight gap signal (120-bar stabilization)
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.98, 1.02)))

    # 2. Multi-Horizon Trends: 120-bar trend quality + 20-bar reversal
    # Blending horizons helps capture both structural persistence and short-term mean reversion
    log_range = np.log((high / (low + 1e-9)).clip(1, 5))**2
    parkinson = log_range.rolling(120).mean()
    trend_120 = RSQUARE_T(c, 120) / (parkinson + 1e-9)
    reversal_20 = RANK(-ret.rolling(20).mean())

    # 3. Robust Liquidity: Rank-based Amihud instead of exponential to avoid outliers
    amihud = (ret.abs() / (val + 1e-6)).rolling(120).mean()
    liquidity_factor = RANK(-amihud)

    # 4. Intraday Microstructure: VWAP vs Close price pressure
    vwap_deviation = RANK((vwap - c) / (c + 1e-9))

    # 5. Regime Mask: Market return volatility relative to long-term average
    mkt_vol = TS_STD(mkt_ret, 120) + 1e-9
    regime_mask = np.tanh(1.5 * mkt_ret.rolling(120).mean() / mkt_vol)

    # 6. Signal Synthesis: Weighted combination of multi-horizon factors
    # Increased focus on trend and reversal mix to stabilize the Martin ratio
    raw_signal = (0.25 * RANK(trend_120) + 
                  0.25 * overnight_gap + 
                  0.25 * liquidity_factor + 
                  0.25 * (0.5 * reversal_20 + 0.5 * vwap_deviation))

    # 7. Smoothing: Consistent long decay to minimize turnover and regularizer penalty
    smoothed_signal = DECAYLINEAR(raw_signal, 120) * regime_mask

    # 8. Final scaling by volatility for cross-sectional stability
    std_adj = np.sqrt(parkinson) + 1e-9
    final_signal = smoothed_signal / std_adj

    # Return final rank for cross-sectional participation
    return RANK(final_signal)