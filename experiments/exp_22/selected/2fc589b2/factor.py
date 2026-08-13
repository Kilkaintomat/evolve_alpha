from __future__ import annotations
import pandas as pd
from helper import RANK, TS_RANK, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components for price-volume interplay
    # c: close price, v: ruble turnover, r: daily return
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    r = panel['ret'].unstack('secid')
    
    # 1. Price Momentum/Reversal Component (20-day window to avoid 30-day saturation)
    # Captures normalized price position within a rolling window
    price_rank = TS_RANK(c, 20)
    
    # 2. Liquidity Filter: Higher turnover (value) = higher liquidity
    # We use RANK to get a cross-sectional liquidity weight
    liq_weight = RANK(v)
    
    # 3. Volatility Normalization: Dampen noisy signals in high-volatility regimes
    # Uses trailing 20-day standard deviation
    vol = TS_STD(r, 20)
    vol_norm = ZSCORE(1.0 / (vol + 1e-6))
    
    # Combine: Rank-based momentum filtered by liquidity and volatility
    # The interaction reduces churn (turnover_reg) and stabilizes the signal (martin_recency)
    factor = price_rank * liq_weight * vol_norm
    
    # Return cross-sectional rank of the combined signal to map into decision space
    return RANK(factor)