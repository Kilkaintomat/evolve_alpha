from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input data for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    prev_close = close.shift(1)

    # 1. Microstructure pressure: Close-VWAP divergence captures intraday liquidity pressure
    # Normalize cross-sectionally to ensure consistency
    pressure = RANK((close - vwap) / (close + 1e-9))

    # 2. Amihud Liquidity: Absolute return / Ruble value traded
    # Captures price impact per unit of liquidity, a structural anomaly
    amihud = RANK(ret.abs() / (value.rolling(20).mean() + 1e-9))

    # 3. Overnight Gap Return: (Open_t / Close_{t-1}) - 1
    # Captures informational drift independent of intraday churn
    gap = RANK((open_p / (prev_close + 1e-9)) - 1)

    # 4. Volatility-scaled aggregate
    # Dividing by rolling std penalizes volatile, unreliable signals (lowers drawdown)
    rolling_std = ret.rolling(20).std() + 1e-9
    vol_scaler = RANK(1.0 / rolling_std)
    
    # Combine signals: Pressure, Liquidity, and Gap
    # Result is smoothed with an EMA(30) to stabilize turnover and reduce transaction costs
    raw_factor = (-pressure + amihud + gap) * vol_scaler
    
    # Return Z-scored factor to ensure ranking stability across the cross-section
    return ZSCORE(EMA(raw_factor, 30))