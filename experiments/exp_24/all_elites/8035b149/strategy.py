from __future__ import annotations
import pandas as pd
from helper import TS_SUM, SHIFT, DECAYLINEAR, REGBETA
from seed_pools.ops import GREATER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide format for cross-sectional operations
    close = panel['close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Calculate volume momentum as the decay-weighted sum of positive volume changes
    dv = volume - SHIFT(volume, 1)
    # Using DECAYLINEAR to give more weight to recent volume shifts, reducing noise
    vol_signal = DECAYLINEAR(GREATER(dv, 0.0).astype(float) / (dv.abs() + 1e-12), 60)
    
    # Calculate USDRUB trend as a conditioning factor
    rub_trend = (usdrub / SHIFT(usdrub, 20) - 1.0)
    
    # Combine price-volume interaction with macro regime
    # Close to vwap ratio acts as a proxy for intraday price pressure
    vwap = panel['vwap'].unstack('secid')
    pressure = (close / vwap - 1.0)
    
    # Residualize the signal against market returns to ensure beta-neutrality
    raw_factor = vol_signal * pressure * rub_trend
    beta = REGBETA(raw_factor, mkt_ret, 252)
    factor = raw_factor - beta.shift(1) * mkt_ret
    
    return factor