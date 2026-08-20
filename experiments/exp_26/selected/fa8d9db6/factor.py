from __future__ import annotations
import numpy as np
import pandas as pd
from helper import EMA, ZSCORE, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input data for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Microstructure pressure: Close-VWAP divergence captures intraday liquidity pressure
    # ZSCORE normalization provides cross-sectional consistency
    pressure = ZSCORE((close - vwap) / (close + 1e-9))

    # 2. Amihud Liquidity: Absolute return / Ruble value traded
    # This captures the price impact per unit of liquidity, a structural anomaly
    amihud = ZSCORE(ret.abs() / (value + 1e-9).rolling(20).mean())

    # 3. Volume-weighted trend conditioning
    # 30-day window to capture longer-term information diffusion
    vw_trend = ZSCORE(EMA(ret * vol, 30) / (EMA(vol, 30) + 1e-9))

    # 4. Volatility-scaled aggregate
    # RANK(1/std) prevents extreme weight concentration compared to raw division
    vol_scaler = RANK(1.0 / (ret.rolling(20).std() + 1e-9))
    
    # Combine signals: Pressure, Liquidity shock, and Trend
    # We aggregate these components using non-linear interaction logic
    raw_factor = (-pressure + amihud + vw_trend) * vol_scaler
    
    # 5. Return a long-window smoothed factor to stabilize turnover and reduce transaction costs
    # The window of 40 ensures signal persistence, addressing the short information decay seen in the parent
    return ZSCORE(EMA(raw_factor, 40))