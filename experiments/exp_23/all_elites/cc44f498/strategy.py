from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, SCALE, DECAYLINEAR, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data components for signal construction
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: VWAP divergence captures liquidity pressure
    # Standardizing against dollar value provides a unit-invariant measure of pressure
    vwap = panel['vwap'].unstack('secid')
    vwap_bias = (c - vwap) / (vwap + 1e-12)

    # 2. Amihud liquidity proxy: captures friction as absolute return per unit of volume
    # Higher values imply lower liquidity and higher potential for mean reversion
    amihud = (ret.abs() / (val + 1e-6)).replace([np.inf, -np.inf], np.nan)
    
    # 3. Intensity composite: blend divergence and liquidity friction
    # Using SCALE(RANK()) to ensure equal weight before aggregation
    raw_signal = SCALE(RANK(vwap_bias)) + SCALE(RANK(amihud))

    # 4. Smoothing: 90-day DECAYLINEAR to lower turnover and improve sustainability
    # Higher window ensures the signal remains relevant for longer durations
    smoothed_signal = DECAYLINEAR(raw_signal, 90)

    # 5. Beta-neutralization: Remove market beta to focus on idiosyncratic alpha
    # 252-day window ensures robust trailing beta estimation
    beta = REGBETA(ret, mkt, 252)
    neutralized = smoothed_signal - (beta.shift(1) * mkt)

    # 6. Volatility-scaling: Penalize high-variance names to stabilize path quality
    # This directly addresses the negative Martin_recency observed in simpler factors
    vol = TS_STD(ret, 20) + 1e-6
    final_signal = neutralized / vol

    # 7. Final cross-sectional ranking provides a standard signal for the long-only book
    return RANK(final_signal)