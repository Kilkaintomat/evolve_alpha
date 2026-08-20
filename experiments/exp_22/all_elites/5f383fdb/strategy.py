from __future__ import annotations
import numpy as np
import pandas as pd
from helper import REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack required market and security level data
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure Alpha: measure deviation of price from volume-weighted average price
    # This captures short-term institutional pressure and liquidity footprints.
    # Normalizing by vwap relative to close provides a scale-invariant signal.
    price_pressure = (c - vwap) / vwap
    
    # 2. Beta Neutralization: estimate beta on a 252-day window to isolate idiosyncratic returns.
    # Using REGBETA to neutralize the market component which contributes to turnover regularizer penalty.
    beta = REGBETA(ret, mkt, 252)
    residual = ret - beta.shift(1) * mkt
    
    # 3. Combine microstructure signal with residual momentum.
    # Using a rolling mean to stabilize the signal and reduce the high turnover churn.
    # The factor combines the liquidity friction (price_pressure) with the trend of the residual.
    factor = price_pressure + TS_MEAN(residual, 20)
    
    # Return the cross-sectional factor; NaNs inherently handled by the harness.
    return factor