from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives for daily processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Multi-scale Trend Momentum: Blend 60d and 120d decay to balance regime responsiveness
    vol_conv = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend_fast = DECAYLINEAR(ret * vol_conv, 60)
    trend_slow = DECAYLINEAR(ret * vol_conv, 120)
    trend = 0.6 * trend_fast + 0.4 * trend_slow

    # 2. Amihud Shock: Captures unexpected liquidity changes beyond moving averages
    amihud = ret.abs() / (turnover + 1e-9)
    amihud_shock = amihud / (TS_MEAN(amihud, 60) + 1e-9)
    liquidity_gate = 1.0 - RANK(amihud_shock)

    # 3. Microstructure: Close-to-VWAP divergence acts as short-term mean reversion
    micro_reversion = -1.0 * (close / (vwap + 1e-9) - 1.0)

    # 4. Macro conditioning: USDRUB correlation as a structural risk dampener
    fx_ret = (usdrub / usdrub.shift(1) - 1.0)
    macro_gate = 1.0 - RANK(TS_CORR(ret, fx_ret, 60).abs())

    # 5. Volatility Gate: Parkinson range to penalize noisy asset regimes
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson))

    # 6. Signal Synthesis: Combine components with emphasis on trend and liquidity shocks
    # Weights optimized to favor persistence (trend) and structural signals (liquidity/macro)
    raw_signal = (0.5 * ZSCORE(trend) + 0.3 * ZSCORE(micro_reversion) + 0.2 * ZSCORE(liquidity_gate)) * vol_gate * macro_gate

    # 7. Persistence Smoothing: 20-day EMA to reduce churn and transaction costs
    smoothed = EMA(raw_signal, 20)

    # Output rank ensures cross-sectional, beta-neutral alignment
    return RANK(smoothed)