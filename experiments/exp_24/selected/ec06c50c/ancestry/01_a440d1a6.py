from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, SHIFT, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    pc = panel['close'].shift(1).unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')

    # Component 1: Execution pressure (return-based deviation from vwap)
    exec_pressure = (c - vwap) / (c + 1e-9)

    # Component 2: Overnight gap vs Intraday return
    # Captures mean reversion or momentum in the overnight period
    gap = (o / pc) - 1.0
    intraday = (c / o) - 1.0
    gap_signal = gap - intraday

    # Component 3: Beta-neutral residual return
    # Use 60-day window for faster beta adaptation
    beta = REGBETA(ret, mkt_ret, 60)
    alpha_ret = ret - beta.shift(1) * mkt_ret

    # Component 4: Liquidity-weighted impact
    impact_bias = (val / (vol + 1e-9)) / (c + 1e-9)

    # Combine signals and standardize
    # Incorporate gap signal to diversify information source
    raw_signal = ZSCORE(exec_pressure) + ZSCORE(alpha_ret) - ZSCORE(impact_bias) + ZSCORE(gap_signal)

    # Use responsive 30-day Parkinson range volatility for regime scaling
    parkinson_vol = (np.log(h / (lo + 1e-9))**2).rolling(30).mean()

    # Apply agility-focused smoothing
    # 20-day decay window balances stability with responsiveness
    adaptive_signal = raw_signal / (parkinson_vol + 1e-9)
    smoothed_signal = DECAYLINEAR(adaptive_signal, 20)

    # Return final rank for long-only book eligibility
    return RANK(smoothed_signal)