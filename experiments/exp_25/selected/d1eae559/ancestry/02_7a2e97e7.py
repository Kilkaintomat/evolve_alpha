from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, EMA, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primary price components for liquidity-adjusted signals
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Calculate beta-residual returns to focus on stock-specific skill rather than market beta exposure
    beta = REGBETA(ret, mkt_ret, 252)
    res_ret = ret - beta * mkt_ret.shift(1)

    # Quantify pricing pressure: deviation of close price from VWAP normalized by price level
    # This captures microstructure friction where prices tend to revert to volume-weighted averages
    price_pressure = (vwap - c) / (c + 1e-9)

    # Define macro-regime modulator using the 20-day trend of Brent oil prices
    # This links stock-specific pressure to external energy-sector macro signals
    brent_trend = brent - SHIFT(brent, 20)

    # Combine the anomaly (price-pressure) with the residual return (alpha) and macro filter
    # The interaction captures if price pressure is validated by stock-specific momentum
    raw_signal = price_pressure * brent_trend + res_ret

    # Smooth the resulting signal with a 20-day EMA to reduce churn and transaction costs
    # This ensures rank autocorrelation stays high, minimizing turnover regularizer impact
    smoothed_signal = EMA(raw_signal, 20)

    # Perform final cross-sectional rank to ensure relative ordering robustness across the universe
    return RANK(smoothed_signal)