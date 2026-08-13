from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price components to build institutional flow signal
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # Institutional flow proxy: deviation of closing price from VWAP
    # Positive values suggest distribution (close < vwap), negative suggest accumulation (close > vwap)
    price_flow = (close - vwap) / close
    
    # Parkinson Volatility (high/low range) to scale signal confidence
    # Volatility is estimated over 20-day rolling window to keep signal robust
    parkinson_vol = (1.0 / (4 * 20 * 0.693)) * ((high / low).apply(lambda x: x**2).rolling(20).mean())
    
    # Signal is the flow proxy inversely scaled by volatility
    # We use RANK to ensure cross-sectional stability
    signal = RANK(price_flow / (parkinson_vol + 1e-6))
    
    # Apply DECAYLINEAR to smooth the signal temporally and reduce turnover penalty
    # This reduces signal churn and improves the fitness-adjusted RankICIR
    return DECAYLINEAR(signal, 10)