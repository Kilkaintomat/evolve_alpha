from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, SCALE, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    # Calculate range, handle potential div by zero
    rng = (h - lo).replace(0.0, np.nan)
    # Compute volume-weighted intraday pressure
    # Measures if closing price is closer to high (positive) or low (negative)
    pressure = (((c - lo) - (h - c)) / rng) * v
    # Smooth signal to reduce turnover and increase information horizon
    smoothed_pressure = DECAYLINEAR(pressure, 20)
    # Beta-neutralize the return component to target idiosyncratic alpha
    beta = REGBETA(ret, mkt, 252).shift(1)
    residual_move = ret - beta * mkt
    # Rank the smoothed pressure and combine with residual return signal
    # This hybrid approach captures both volume flow and relative performance
    factor = SCALE(RANK(smoothed_pressure)) + SCALE(RANK(residual_move.shift(1)))
    return factor