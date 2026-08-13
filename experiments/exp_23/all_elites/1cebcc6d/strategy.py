from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, DECAYLINEAR, TS_MEAN, SIGN, DELTA, TS_MAX, TS_MIN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data fields
    c = panel['close'].unstack('secid')
    prev_c = c.shift(1)
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Microstructure: Price/VWAP reversion + Overnight gap decomposition
    # Pressure captures liquidity exhaustion; Gap captures overnight information
    pressure = (c / (vwap + 1e-9)) - 1.0
    gap = (open_p / (prev_c + 1e-9)) - 1.0
    # Combined signal normalized by ZSCORE for cross-sectional stability
    raw_pressure_gap = ZSCORE(pressure + 0.5 * gap)
    
    # Parkinson range for volatility identification
    parkinson = (TS_MAX(h, 20) / (TS_MIN(l, 20) + 1e-9))
    
    # Volatility of Volatility penalization: dampens signals in unstable regimes
    vol_of_vol = TS_STD(parkinson, 60)
    vol_gate = 1.0 / (1.0 + vol_of_vol)
    
    # Conviction factor using relative turnover in rubles
    adv60 = TS_MEAN(vol * c, 60)
    conviction = ((vol * c) / (adv60 + 1e-9)) / (parkinson + 0.1)
    
    # Slow decay component for persistence: DECAYLINEAR reduces turnover vs EMA
    smoothed_signal = DECAYLINEAR(raw_pressure_gap * conviction * vol_gate, 120)
    
    # Macro-conditioned tilt: USDRUB trend alignment
    macro_trend = SIGN(DELTA(usdrub, 20))
    
    # Final alpha product
    final_signal = smoothed_signal * macro_trend
    
    # Return final ranked factor to ensure tail underperformance and cross-sectional consistency
    return ZSCORE(final_signal)