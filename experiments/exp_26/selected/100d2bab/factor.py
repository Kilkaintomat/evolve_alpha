from __future__ import annotations
import pandas as pd
from helper import EMA, ZSCORE, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input data for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Microstructure pressure: Close-VWAP divergence captures intraday liquidity pressure
    # Normalized to represent relative price displacement
    pressure = ZSCORE((close - vwap) / (close + 1e-9))

    # 2. Amihud Liquidity: Absolute return / Ruble value traded
    # Captures price impact per unit of liquidity, a structural anomaly
    amihud = ZSCORE((ret.abs() / (value + 1e-9)).rolling(20).mean())

    # 3. Volume-weighted trend conditioning
    # 20-day window captures information diffusion without excessive lag
    vw_trend = ZSCORE(EMA(ret * vol, 20) / (EMA(vol, 20) + 1e-9))

    # 4. Volatility-scaled aggregate
    # Using rank-based scaling to normalize the penalty, preventing outlier dominance
    vol_penalty = RANK(ret.rolling(20).std() + 1e-9)
    
    # Combine signals: Additive interaction of liquidity and price pressure
    # Negated pressure because divergence usually mean-reverts
    raw_factor = (-pressure + amihud + vw_trend) * (1.0 - vol_penalty)
    
    # Return Z-scored factor with 40-day EMA to ensure signal persistence and reduce turnover cost
    # The span 40 significantly reduces annual signal turnover compared to previous span 8
    return ZSCORE(EMA(raw_factor, 40))