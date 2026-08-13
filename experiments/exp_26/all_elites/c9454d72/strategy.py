from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_CORR, RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    adj_close = panel['adj_close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Beta-neutral residual return construction
    # Estimate beta over 252 days to strip out index factor sensitivity
    beta = REGBETA(ret, mkt_ret, 252)
    residual = ret - beta.shift(1) * mkt_ret

    # 2. Amihud-inspired illiquidity signal
    # Use rank to standardize cross-sectional distributions; 60-day median captures slow regime shifts
    amihud = (residual.abs() / (value + 1e-9)).rolling(60).median()
    illiquidity_rank = RANK(amihud)

    # 3. Volume-Price Interplay signal
    # Correlate returns with volume to identify conviction-backed moves
    price_ret = adj_close / adj_close.shift(1) - 1.0
    pv_corr = TS_CORR(price_ret, volume, 60)

    # 4. Synthesize composite alpha
    # Liquidity and conviction-based flow interaction
    raw_factor = illiquidity_rank * pv_corr

    # 5. Long-window decay smoothing 
    # Increased to 60 days to enforce lower churn and meet turnover constraints
    smoothed_factor = DECAYLINEAR(raw_factor, 60)

    # Return final alpha signal as cross-sectional ranks
    return RANK(smoothed_factor)