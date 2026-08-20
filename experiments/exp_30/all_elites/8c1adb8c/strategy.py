from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primary data structures
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Calculate intraday vs overnight components
    # Overnight gap reversal: stocks that gap up often revert
    gap = (o / c.shift(1)) - 1
    # Intraday liquidity pressure: relative difference between VWAP and Close
    pressure = (c / vwap) - 1

    # Combine components to form an intraday mean-reversion signal
    raw_signal = -(gap + pressure)

    # Residualize against the market to ensure beta-neutral alpha
    beta = REGBETA(raw_signal, mkt, 60)
    residual = raw_signal - (beta * mkt)

    # Smooth the signal to reduce transaction costs (turnover penalty)
    smoothed = EMA(residual, 10)

    # Z-score cross-sectionally to ensure stability and uniform dispersion
    return ZSCORE(smoothed)