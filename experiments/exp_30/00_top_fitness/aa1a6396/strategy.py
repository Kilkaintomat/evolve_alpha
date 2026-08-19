from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT, TS_MAX, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for efficient cross-sectional vectorized operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')

    # Liquidity proxy: median ruble turnover over 60 bars to filter noise
    # Rank-based filtering minimizes style crowding compared to raw scaling
    liq_rank = RANK(v.rolling(60).median())

    # Distance to 252-bar high: momentum anchor for cross-sectional ranking
    # Normalize by the rolling high to capture trend consistency
    dist_to_high = c / TS_MAX(high, 252)
    mom_factor = ZSCORE(dist_to_high)

    # Microstructure friction: price vs VWAP
    # Capturing intraday mean-reversion pressure
    pressure = (c / vwap.replace(0, 1e-6)) - 1

    # Combine momentum anchor with microstructure pressure
    # We subtract pressure to bet on mean reversion while following the momentum anchor
    raw_alpha = mom_factor - ZSCORE(pressure)

    # Apply 90-bar EMA smoothing to reduce turnover and align with execution lag
    # This maintains enough persistence while reacting to new microstructure data
    smoothed_alpha = EMA(raw_alpha, 90)

    # Final cross-sectional normalization for rank-based selection
    # This ensures the book holds top-decile names consistently
    return ZSCORE(smoothed_alpha * liq_rank)