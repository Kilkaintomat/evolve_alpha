from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, SCALE, CORR, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data into wide format
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Parkinson volatility (high/low range) as a proxy for structural intraday risk
    parkinson_vol = (np.log(high / low) ** 2) / (4 * np.log(2))
    
    # Informed flow: rolling 20d correlation between return and volume
    # This captures whether buying pressure is associated with price appreciation
    flow_persistence = CORR(ret, volume, 20)
    
    # Normalize the flow signal using cross-sectional rank scaling per day
    # This ensures consistent signal distribution for portfolio construction
    raw_signal = SCALE(RANK(flow_persistence)) * 0.7 + SCALE(RANK(parkinson_vol)) * 0.3
    
    # Smooth the signal to reduce daily turnover costs and increase information decay horizon
    # EMA(..., 20) balances responsiveness to regime shifts with sufficient persistence
    smoothed_factor = EMA(raw_signal, 20)
    
    # Return the ranking factor; NaN values indicate insufficient data points for rolling windows
    return smoothed_factor