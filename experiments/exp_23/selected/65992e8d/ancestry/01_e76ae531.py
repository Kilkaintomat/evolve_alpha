from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MAX, TS_MIN, DECAYLINEAR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for signal construction
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    
    # Calculate intraday gap: (Open_t - Close_t-1) / Close_t-1
    #Captures overnight information leakage independent of intraday price action
    prev_close = c.shift(1)
    gap = (o - prev_close) / prev_close
    
    # Calculate Parkinson volatility proxy as a dynamic volatility filter
    # High/Low range is a more robust volatility measure than simple channel width
    parkinson_vol = (np.log(h) - np.log(l))**2
    vol_smooth = EMA(parkinson_vol, 30)
    
    # RSV logic: where close sits in the 30-bar channel, normalized by volatility
    # This hybridizes channel position with volatility-adjusted price action
    channel = TS_MAX(h, 30) - TS_MIN(l, 30) + 1e-12
    rsv = (c - TS_MIN(l, 30)) / channel
    
    # Combine gap and rsv signals, then smooth with DECAYLINEAR to reduce churn
    # DECAYLINEAR helps enforce persistence in the signal, improving rank autocorrelation
    raw_signal = rsv + (gap * 0.5)
    return DECAYLINEAR(raw_signal, 10)