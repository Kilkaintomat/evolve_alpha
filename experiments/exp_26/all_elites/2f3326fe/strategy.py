from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, DECAYLINEAR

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

    # 1. Macro-Conditioning: Non-linear gate using sigmoid logic to dampen during volatile regimes
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    brent_trend = (brent / brent.shift(60)) - 1.0
    # Use exponential dampening instead of hard RANK subtraction to preserve cross-sectional signal
    macro_gate = 1.0 / (1.0 + (fx_trend.abs() + brent_trend.abs()).rolling(60).mean() * 5.0)

    # 2. Hybrid Trend Momentum: 60/120 decaying volume-weighted momentum
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend = 0.4 * DECAYLINEAR(ret * vol_conviction, 60) + 0.6 * DECAYLINEAR(ret * vol_conviction, 120)

    # 3. Microstructure: Normalized close-to-vwap mean reversion
    amihud = ret.abs() / (value + 1e-9)
    micro_reversion = ((close / (vwap + 1e-9)) - 1.0) * (1.0 - RANK(amihud))

    # 4. Volatility Dampener: Parkinson range for risk-adjusted scaling
    parkinson = (np.log(high) - np.log(low)).pow(2)
    vol_gate = 1.0 / (1.0 + RANK(EMA(parkinson, 60).pow(0.5)).pow(1.5))

    # 5. Overnight Momentum: Capturing information diffusion gaps
    gap_signal = ((open_p / close_prev) - 1.0) * (vol / (TS_MEAN(vol, 60) + 1e-9))

    # 6. Signal Synthesis: ZSCORE components to balance contributions and apply gates
    # Standardizing components ensures equal weight influence
    raw_signal = (0.4 * ZSCORE(trend) - 0.3 * ZSCORE(micro_reversion) + 0.3 * ZSCORE(gap_signal)) * vol_gate * macro_gate

    # Increase smoothing to 5 bars to reduce turnover and enhance stability
    return RANK(EMA(raw_signal, 5))