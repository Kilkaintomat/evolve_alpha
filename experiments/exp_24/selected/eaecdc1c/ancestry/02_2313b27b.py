from __future__ import annotations
import pandas as pd
from helper import SHIFT, TS_STD, TS_MEAN
from seed_pools.ops import SMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data into wide format
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    # Normalize volume by 60-day median to account for market liquidity shocks
    v_norm = v / v.rolling(60).median()
    # Relative intraday price placement as a mean reversion proxy
    price_range = (h - l)
    rel_pos = (c - l) / (price_range.replace(0, 1e-9))
    # Signal: (volatility-adjusted) range-based divergence normalized for liquidity
    raw_signal = ((h + l) / 2 - (SHIFT(h, 1) + SHIFT(l, 1)) / 2) * price_range / v_norm
    # Apply volatility scaling over 20 days to improve drawdown management
    vol = TS_STD(panel['ret'].unstack('secid'), 20)
    scaled_signal = raw_signal / (vol + 1e-9)
    # Increase smoothing window to 30 to reduce signal turnover (target autocorr >= 0.9)
    return SMA_CN(scaled_signal * rel_pos, 30, 2)