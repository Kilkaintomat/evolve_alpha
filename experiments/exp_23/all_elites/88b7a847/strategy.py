from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, SCALE, TS_ARGMAX, REGBETA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core price series for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Calculate microstructure price-pressure intensity
    rng = (h - lo).replace(0.0, np.nan)
    pressure = (((c - lo) - (h - c)) / rng) * v
    
    # Use structural trend component via ARGMAX divergence
    trend_pos = 60 - TS_ARGMAX(c, 60)
    raw_signal = 0.0 - (2.0 * SCALE(RANK(pressure)) - SCALE(RANK(trend_pos)))
    
    # Beta-neutralize using a responsive 60-day rolling window to capture current beta regimes
    beta = REGBETA(raw_signal, mkt, 60)
    resid_signal = raw_signal - beta.shift(1) * mkt
    
    # Integrate Amihud-style liquidity proxy: price movement per unit of volume
    # Helps filter out names with excessive transaction costs
    illiquidity = TS_MEAN(np.abs(ret) / (v + 1e-6), 60)
    liquidity_weight = 1.0 / (illiquidity + 1e-6)
    weighted_signal = resid_signal * liquidity_weight
    
    # Apply adaptive decay to smooth path and reduce turnover
    # Shorter window (15) improves responsiveness to recent market shifts
    smoothed_signal = DECAYLINEAR(weighted_signal, 15)
    
    # Final cross-sectional ranking ensures stable exposure to the liquid 50-name universe
    return RANK(smoothed_signal)