from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, DECAYLINEAR, CORR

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

    # 1. Multi-Factor Macro-Conditioning: Trend in FX and Brent to scale the signal
    # Using 60-day lookbacks to capture shifts in dual commodity-currency macro-regime
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    brent_trend = (brent / brent.shift(60)) - 1.0
    macro_gate = 1.0 - RANK(fx_trend.abs() + brent_trend.abs())

    # 2. Hybrid Trend Momentum: Combine 60-day and 120-day trends
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend = 0.4 * DECAYLINEAR(ret * vol_conviction, 60) + 0.6 * DECAYLINEAR(ret * vol_conviction, 120)

    # 3. Volume-Weighted Overnight Gap
    gap_signal = (open_p / close_prev - 1.0) * (vol / (TS_MEAN(vol, 60) + 1e-9))

    # 4. Volatility Dampener: Parkinson range squared
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson).pow(2))

    # 5. Amihud-Weighted Mean Reversion: Capture liquidity friction
    # Amihud (abs ret / liquidity) forces stronger reversion on illiquid names
    amihud = ret.abs() / (turnover + 1e-9)
    micro = (close / (vwap + 1e-9) - 1.0) * RANK(amihud)

    # 6. Signal Synthesis: Combine using macro-conditioned weights
    # Weights adjusted to emphasize reversion and gap efficiency
    raw_signal = (0.4 * ZSCORE(trend) - 0.3 * ZSCORE(micro) + 0.3 * ZSCORE(gap_signal)) * vol_gate * macro_gate

    # Final ranking with EMA(3) smoothing for improved signal freshness
    return RANK(EMA(raw_signal, 3))