from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, SCALE, REGBETA, RSQUARE_T, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs; these are the universe-level features available
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Microstructure: Normalized overnight gap; scaled for robustness
    gap_signal = SCALE(np.log(o / (prev_c + 1e-9)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    # Measures structural trend reliability against intra-day noise
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(20, min_periods=10).mean()
    trend_consistency = RSQUARE_T(c, 60) / (parkinson + 1e-9)

    # 3. Liquidity Friction: Size-adjusted friction proxy
    # Value/Volume represents average daily trade price; deviations signal friction
    liquidity_friction = SCALE(val / (vol + 1e-9))

    # 4. Residual Momentum: Isolate stock-specific return persistence
    momentum = (c / c.shift(60) - 1)
    beta = REGBETA(momentum, mkt_ret, 60)
    res_mom = momentum - beta.shift(1) * mkt_ret

    # 5. Volatility Term Structure Dampener: Parkinson volatility ratio
    # Short-term/Long-term range volatility captures shifts in tail risk
    vol_short = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(20).mean()
    vol_long = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60).mean()
    vol_dampener = 1.0 / (1.0 + (vol_short / (vol_long + 1e-9)))

    # 6. Adaptive Regime Filter: Market volatility normalization
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * EMA(mkt_ret, 60) / mkt_vol)

    # 7. Synthesis: Combine signals with liquidity and volatility adjustments
    raw_signal = (0.3 * SCALE(trend_consistency) + 0.3 * SCALE(res_mom) + 0.4 * gap_signal)
    conditioned_signal = raw_signal * vol_dampener * (1.0 - 0.2 * liquidity_friction)

    # 8. Smoothing to reduce turnover
    smoothed_signal = EMA(conditioned_signal, 252) * regime_mask

    # Return cross-sectional rank for stable long-only participation
    return RANK(smoothed_signal)