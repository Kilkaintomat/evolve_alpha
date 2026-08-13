from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, SCALE, DECAYLINEAR, REGBETA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data components for signal construction
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: VWAP divergence captures liquidity pressure
    vwap_bias = (c - vwap) / (vwap + 1e-12)

    # 2. Volume-conditioned reversal: capture idiosyncratic price pressure via corr(ret, vol)
    # This replaces the redundant Amihud proxy to improve style diversification
    vol_reversal = TS_CORR(ret, v, 20)
    
    # 3. Intensity composite: blend divergence and volume-conditioned friction
    # Using SCALE(RANK()) to ensure equal weight before aggregation
    raw_signal = SCALE(RANK(vwap_bias)) + SCALE(RANK(vol_reversal))

    # 4. Smoothing: 60-day DECAYLINEAR to balance responsiveness and turnover
    smoothed_signal = DECAYLINEAR(raw_signal, 60)

    # 5. Beta-neutralization: Remove market beta to focus on idiosyncratic alpha
    # 252-day window ensures robust trailing beta estimation
    beta = REGBETA(ret, mkt, 252)
    neutralized = smoothed_signal - (beta.shift(1) * mkt)

    # 6. Parkinson volatility scaling: mitigate erratic regimes and improve path quality
    # Using H/L log range to capture microstructure noise more effectively than TS_STD
    parkinson = (h / (l + 1e-8)).apply(lambda x: 0.361 * (x**2)).rolling(20).mean()
    vol_scale = (parkinson + 1e-9)**0.5
    final_signal = neutralized / vol_scale

    # 7. Final cross-sectional ranking provides a standard signal for the long-only book
    return RANK(final_signal)