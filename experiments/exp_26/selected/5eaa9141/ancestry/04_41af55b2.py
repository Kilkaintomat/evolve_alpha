from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, DECAYLINEAR, TS_SUM

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpacking market primitives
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
    value = panel['value'].unstack('secid')

    # 1. Macro-Conditioning: Dual-asset trend gate to adjust sensitivity
    # Combining FX and Commodity trends to sense macro-regime shifts
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    brent_trend = (brent / brent.shift(60)) - 1.0
    macro_gate = 1.0 - RANK(fx_trend.abs() + brent_trend.abs())

    # 2. Hybrid Trend Momentum: 60/120 decaying volume-weighted momentum
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend_fast = DECAYLINEAR(ret * vol_conviction, 60)
    trend_slow = DECAYLINEAR(ret * vol_conviction, 120)
    trend = 0.4 * trend_fast + 0.6 * trend_slow

    # 3. Microstructure: Amihud-weighted close-to-vwap mean reversion
    # Amihud proxy measures liquidity-adjusted price noise
    amihud = ret.abs() / (value + 1e-9)
    micro_reversion = ((close / (vwap + 1e-9)) - 1.0) * (1.0 - RANK(amihud))

    # 4. Volatility Dampener: Decay-weighted Parkinson range to track recent risk
    # Parkinson proxy uses High/Low to estimate intraday volatility
    parkinson = (np.log(high) - np.log(low)).pow(2)
    parkinson_decay = EMA(parkinson, 60).pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson_decay).pow(2))

    # 5. Overnight Momentum: Capturing information diffusion gaps
    overnight_gap = (open_p / close_prev) - 1.0
    gap_signal = overnight_gap * (vol / (TS_MEAN(vol, 60) + 1e-9))

    # 6. Signal Synthesis: Combining components with macro-scaling
    raw_signal = (0.4 * ZSCORE(trend) - 0.3 * ZSCORE(micro_reversion) + 0.3 * ZSCORE(gap_signal)) * vol_gate * macro_gate

    # Output ranked signal with EMA(3) smoothing for improved responsiveness
    return RANK(EMA(raw_signal, 3))