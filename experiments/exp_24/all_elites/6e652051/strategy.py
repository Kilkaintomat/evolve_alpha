from __future__ import annotations
import pandas as pd
from helper import REGBETA, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel series: close price, vwap, and market returns
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    # Calculate VWAP-to-Close deviation as a proxy for microstructure pressure
    # High deviation implies potential mean reversion or momentum exhaustion
    dev = (c - v) / c
    # Normalize by trailing 20-day volatility to penalize erratic/volatile price behavior
    # This helps in filtering for more stable, quality price-volume signals
    std = TS_STD(dev, 20)
    norm_dev = dev / (std + 1e-12)
    # Smooth the signal across a 20-day window to reduce turnover and increase rank persistence
    # DECAYLINEAR prioritizes more recent information while damping high-frequency noise
    smoothed_alpha = DECAYLINEAR(norm_dev, 20)
    # Residualize the factor against the market return to isolate individual stock alpha
    # This mitigates beta-exposure bias which often hurts Sharpe in long-short analysis
    beta = REGBETA(smoothed_alpha, mkt, 250)
    factor = smoothed_alpha - beta.shift(1) * mkt
    return factor