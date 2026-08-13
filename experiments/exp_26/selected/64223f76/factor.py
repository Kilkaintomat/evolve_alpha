from __future__ import annotations
import pandas as pd
from helper import TS_SUM, SHIFT, TS_STD, CORR, RANK, ZSCORE
from seed_pools.ops import GREATER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract close and volume
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # Daily log returns to stabilize price growth
    ret = (c / SHIFT(c, 1)) - 1
    
    # RSI-style price momentum over 60 days
    price_up = TS_SUM(GREATER(ret, 0.0), 60)
    price_down = TS_SUM(GREATER(-ret, 0.0), 60)
    rsi = (price_up - price_down) / (TS_SUM(ret.abs(), 60) + 1e-12)
    
    # Volume-Price correlation: Does volume confirm the price trend?
    # This captures liquidity-informed momentum, reducing style overlap with plain price momentum.
    vol_price_corr = CORR(ret, v, 20)
    
    # Volatility normalization: adjust by trailing 60-day standard deviation to penalize lottery behavior.
    vol_adj = TS_STD(ret, 60) + 1e-12
    
    # Combine RSI and Volume interaction, normalized by volatility.
    # Using ZSCORE to ensure cross-sectional consistency across names.
    raw_signal = (rsi + vol_price_corr) / vol_adj
    
    return ZSCORE(raw_signal)