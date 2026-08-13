from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MAX, TS_MIN, TS_SUM, ZSCORE, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data and unstack to wide frames
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # 1. Microstructure range metric: High-Low range relative to daily close
    # Acts as a proxy for volatility and liquidity frictions.
    rng = (TS_MAX(h, 20) - TS_MIN(l, 20)) / c.replace(0.0, np.nan)
    
    # 2. Volume-Price flow: Volume scaled by price volatility
    # Captures liquidity demand and information diffusion.
    vol_flow = DECAYLINEAR(v * (c / c.shift(1)), 20) / (v.rolling(60).median() + 1e-9)
    
    # 3. Combine signals into a raw factor
    # Using ZSCORE to normalize cross-sectionally and ensure stable ranking.
    raw_signal = ZSCORE((rng * -1.0) + vol_flow)
    
    # 4. Final smoothing
    # EMA with 10-day lookback reduces noise and lowers turnover regularizer.
    factor = EMA(raw_signal, 10)
    
    return factor