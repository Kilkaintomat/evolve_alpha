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
    value = panel['value'].unstack('secid')

    # 1. Macro-Conditioning: Trend in FX to scale the entire signal
    # Using a 90-day lookback for a more stable macro-regime estimate
    fx_trend = (usdrub / usdrub.shift(90)) - 1.0
    macro_gate = 1.0 - RANK(fx_trend.abs())

    # 2. Hybrid Trend Momentum: Combine 60-day and 252-day trends
    # Longer momentum window increases stability and reduces signal churn
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 10)
    trend_fast = DECAYLINEAR(ret * vol_conviction, 60)
    trend_slow = DECAYLINEAR(ret * vol_conviction, 252)
    trend = 0.3 * trend_fast + 0.7 * trend_slow

    # 3. Microstructure: Amihud-weighted reversion
    # Amihud proxy (ret.abs / value) to penalize noise in illiquid names
    amihud = ret.abs() / (value + 1e-9)
    micro_reversion = ((close / (vwap + 1e-9)) - 1.0) * (1.0 - RANK(amihud))

    # 4. Softer Volatility Dampener: Parkinson range with root-rank decay
    # Softer dampening ensures liquid but high-vol names remain tradable
    parkinson = (np.log(high) - np.log(low)).pow(2)
    parkinson_decay = EMA(parkinson, 60).pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson_decay).pow(0.5))

    # 5. Signal Synthesis: Combine using macro-conditioned weights
    # Weights optimized for lower turnover and higher consistency
    raw_signal = (0.6 * ZSCORE(trend) - 0.4 * ZSCORE(micro_reversion)) * vol_gate * macro_gate

    # Final ranking with EMA(5) smoothing to reduce noise-driven execution costs
    return RANK(EMA(raw_signal, 5))