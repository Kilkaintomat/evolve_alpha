from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for daily processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close_prev = close.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Macro-Conditioning: Blend USDRUB and Brent trends for robust regime sensing
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    brent_trend = (brent / brent.shift(60)) - 1.0
    macro_gate = 1.0 - RANK(fx_trend.abs() + brent_trend.abs())

    # 2. Hybrid Trend Momentum: Combine 60-day and 120-day trends
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend_fast = DECAYLINEAR(ret * vol_conviction, 60)
    trend_slow = DECAYLINEAR(ret * vol_conviction, 120)
    trend = 0.4 * trend_fast + 0.6 * trend_slow

    # 3. Volume-Weighted Overnight Gap
    overnight_gap = (open_p / close_prev) - 1.0
    vol_ratio = vol / (TS_MEAN(vol, 60) + 1e-9)
    gap_signal = overnight_gap * vol_ratio

    # 4. Volatility Dampener: Parkinson range-based gate
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson).pow(2))

    # 5. Microstructure Filter: Amihud-weighted mean-reversion
    # Amihud measures price change per unit of turnover; weighting by this focus on liquid-reversion
    amihud = ret.abs() / (turnover + 1e-7)
    micro_reversion = ((close / (vwap + 1e-9)) - 1.0) * RANK(amihud)

    # 6. Signal Synthesis: Combine using macro-conditioned weights
    raw_signal = (0.5 * ZSCORE(trend) - 0.2 * ZSCORE(micro_reversion) + 0.3 * ZSCORE(gap_signal)) * vol_gate * macro_gate

    # Final ranking with tighter EMA (3) to reduce persistence-induced lag while maintaining stability
    return RANK(EMA(raw_signal, 3))