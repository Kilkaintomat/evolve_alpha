from __future__ import annotations
import numpy as np
import pandas as pd
from helper import EMA, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input data for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Microstructure pressure: Close-VWAP divergence captures intraday liquidity pressure
    # Using ZSCORE to normalize cross-sectionally for better consistency
    pressure = ZSCORE((close - vwap) / (close + 1e-9))

    # 2. Amihud Liquidity: Absolute return / Ruble value traded
    # Captures price impact per unit of liquidity, a structural anomaly
    amihud = ZSCORE(ret.abs() / (value + 1e-9).rolling(5).mean())

    # 3. Volume-weighted trend conditioning
    # Shortened EMA to 10 days to better capture information diffusion within the decay horizon
    vw_trend = ZSCORE(EMA(ret * vol, 10) / (EMA(vol, 10) + 1e-9))

    # 4. Volatility-scaled aggregate
    # Dividing by rolling std penalizes volatile, unreliable signals (lowers drawdown)
    vol_scaler = 1.0 / (ret.rolling(20).std() + 1e-9)
    
    # Combine signals: Pressure + Liquidity shock + Trend
    # Result is smoothed with an EMA to stabilize turnover and reduce transaction costs
    raw_factor = (-pressure + amihud + vw_trend) * vol_scaler
    
    # Return Z-scored factor to ensure ranking stability across the cross-section
    return ZSCORE(EMA(raw_factor, 8))