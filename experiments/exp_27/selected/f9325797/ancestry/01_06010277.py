from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, TS_STD, SHIFT, TS_MEAN, DECAYLINEAR, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for per-security processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # Parkinson Range Volatility for robust intraday normalization
    # Parkinson range uses high/low, avoiding open/close micro-noise
    parkinson_vol = (np.log(high / low + 1e-9)**2) / (4 * np.log(2))
    vol_adj = TS_MEAN(parkinson_vol, 60).pow(0.5) + 1e-6

    # Gap signal normalized by the Parkinson range to capture overnight risk relative to liquidity
    # Focuses on anomalous overnight moves that are likely to mean-revert or be corrected
    gap = ((open_p / SHIFT(close, 1)) - 1) / vol_adj

    # Macro-regime filter: sign of USDRUB trend (60-bar)
    # Allows the factor to switch sign depending on the FX regime, improving persistence
    usdrub_trend = np.sign(usdrub - SHIFT(usdrub, 60))

    # Flow signal: capture volume-price interaction as a proxy for institutional trading
    # Using CORR(20) to detect persistent accumulation/distribution phases
    flow_signal = CORR(ret, volume, 20)

    # Combined signal construction
    # Interaction of gap, flow, and regime filter creates non-linear alpha
    raw_signal = (gap + flow_signal) * usdrub_trend

    # Temporal smoothing (126-day DECAYLINEAR) 
    # Increased to 126 bars to lower turnover regularizer penalty and favor persistent alpha
    smoothed_signal = DECAYLINEAR(raw_signal, 126)

    # Cross-sectional ranking and normalization
    # Ensures consistent beta-neutral projection and limits the influence of outliers
    return ZSCORE(RANK(smoothed_signal))