from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, DECAYLINEAR, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price/volume for liquidity and volatility analysis
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Institutional pressure: VWAP-to-Close divergence
    # Signals institutional accumulation or distribution pressure
    pressure = (vwap / close) - 1.0
    
    # Abnormal liquidity: current turnover relative to recent 60-bar trend
    # Detects volume-backed price discovery (liquidity events)
    avg_turnover = TS_MEAN(turnover, 60)
    abnormal_vol = turnover / (avg_turnover + 1e-9)
    
    # Parkinson range volatility: high/low range capturing price dispersion
    # Used to scale signal intensity by intraday volatility
    parkinson = (LOG(high / low)) ** 2
    vol_dampener = TS_MEAN(parkinson, 20)
    
    # Combine: pressure * volume / volatility
    # We seek to trade the pressure only when volume confirms and volatility is controlled
    raw_signal = pressure * abnormal_vol / (vol_dampener + 1e-4)
    
    # Apply DECAYLINEAR(60) to enforce low-churn persistence
    # This mitigates high signal turnover (the 0.0025 penalty)
    return DECAYLINEAR(raw_signal, 60)