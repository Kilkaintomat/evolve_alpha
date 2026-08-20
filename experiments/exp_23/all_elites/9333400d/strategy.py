from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, TS_MEAN, SIGN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for microstructure and macro-regime analysis
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Microstructure component: price vs VWAP deviation
    # Captures liquidity exhaustion relative to the daily average price
    pressure = c / vwap - 1.0
    
    # Weight signal by conviction: relative volume (today vs 60-day average)
    # Normalizing by ADV ensures signal reflects abnormal trading activity
    adv60 = TS_MEAN(vol, 60)
    conviction = vol / (adv60 + 1e-9)
    
    # Apply EMA smoothing to the pressure signal to improve rank autocorrelation
    # 20-day window reduces churn compared to the original raw signal
    smoothed_pressure = EMA(pressure * conviction, 20)
    
    # Macro-conditioned tilt: Use USDRUB 20-day trend to sign the alpha
    # This aligns the microstructure anomaly with the current FX regime
    macro_trend = SIGN(DELTA(usdrub, 20))
    
    # Combine into raw signal
    raw_signal = smoothed_pressure * macro_trend
    
    # Normalize across the cross-section to stabilize weights
    return ZSCORE(raw_signal)