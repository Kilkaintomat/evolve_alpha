from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, TS_SUM, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data components for wide-format computation
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    # Calculate Parkinson Range Volatility (robust proxy for log-volatility)
    # Uses range (H/L) to minimize noise relative to TS_STD of returns
    parkinson = (h / l).apply(lambda x: x.rolling(20).apply(lambda y: (y**2).mean())**0.5)
    # Compute price pressure as 20-day return momentum
    price_momentum = DELTA(c, 20) / c
    # Calculate relative turnover to adjust for liquidity
    # Normalizes volume by 60-day average to detect abnormal liquidity
    rel_turnover = v / TS_MEAN(v, 60)
    # Combine price momentum with inverse range volatility and liquidity weightings
    # This mechanism seeks stocks with strong trends, high price-range efficiency (low volatility),
    # and liquidity that validates the trend persistence.
    raw_signal = price_momentum / (parkinson * rel_turnover)
    # Transform into cross-sectional rank for stable, long-only ranking
    return RANK(raw_signal)