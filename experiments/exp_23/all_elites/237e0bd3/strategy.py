from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, TS_MEAN, SIGN, DELTA, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for microstructure and macro-regime analysis
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Microstructure component: price vs VWAP deviation
    # Captures liquidity exhaustion relative to the daily average price
    pressure = c / (vwap + 1e-9) - 1.0
    
    # Volatility normalization: Parkinson range as a proxy for intraday noise
    # Parkinson range uses high/low to identify regime volatility
    parkinson = (TS_MAX(h, 20) / (TS_MIN(l, 20) + 1e-9))
    
    # Weight signal by conviction: relative volume normalized by intraday volatility
    # This dampens signals during periods of high price dispersion
    adv60 = TS_MEAN(vol, 60)
    conviction = (vol / (adv60 + 1e-9)) / (parkinson + 0.1)
    
    # Apply EMA smoothing to the pressure signal to improve rank autocorrelation
    # 60-day window significantly reduces churn compared to the 20-day original
    smoothed_pressure = EMA(pressure * conviction, 60)
    
    # Macro-conditioned tilt: Use USDRUB 20-day trend to sign the alpha
    # This aligns the microstructure anomaly with the current FX regime
    macro_trend = SIGN(DELTA(usdrub, 20))
    
    # Combine into raw signal
    raw_signal = smoothed_pressure * macro_trend
    
    # Normalize across the cross-section to stabilize weights for the long-only book
    return ZSCORE(raw_signal)