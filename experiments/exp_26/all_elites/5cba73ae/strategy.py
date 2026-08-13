from __future__ import annotations
import pandas as pd
from helper import SLOPE_T, DELTA, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary features: close price, vwap, and ret
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Calculate 20-day rolling volatility for normalization
    vol = TS_STD(ret, 20).replace(0, 1e-12)
    
    # Trend component: measure linear slope speed over 30 days
    # Normalized by volatility to dampen impact of high-volatility regimes
    trend = (SLOPE_T(c, 30) / c) / vol
    
    # Microstructure component: VWAP Pressure (Close/VWAP - 1)
    # Captures short-term liquidity-aware mean reversion, normalized by volatility
    vwap_pressure = ((c / vwap) - 1.0) / vol
    
    # Reversal component: 1-day return
    # Smoothed with EMA to reduce churn and high turnover costs
    reversal = EMA(DELTA(c, 1) / c, span=10) / vol
    
    # Combine: Trend (persistence) - VWAP Pressure - Smoothed Reversal
    # The reversal component is smoothed to prevent excessive signal churn
    factor = trend - (0.5 * vwap_pressure) - (0.3 * reversal)
    
    return factor