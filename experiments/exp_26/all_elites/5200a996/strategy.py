from __future__ import annotations
import pandas as pd
from helper import TS_SUM, SHIFT, TS_CORR, ZSCORE, TS_STD
from seed_pools.ops import GREATER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core series
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    # Calculate returns for price-volume correlation and normalized momentum
    ret = c.pct_change(fill_method=None)
    dc = c - SHIFT(c, 1)
    
    # 1. Price-Volume Flow Mechanism: capture microstructure friction/informed trading
    # Higher correlation between price and volume indicates stronger trend conviction
    pv_corr = TS_CORR(ret, v, 60)
    
    # 2. Volatility-scaled Momentum: capture direction with volatility damping
    # Normalize price change by 60d volatility to prevent bias towards high-vol assets
    vol_dampened_momentum = dc / (TS_STD(dc, 60) + 1e-12)
    
    # 3. RSI-style component for regime consistency
    rsi_comp = (TS_SUM(GREATER(dc, 0.0), 60) - TS_SUM(GREATER(-dc, 0.0), 60)) / (TS_SUM(dc.abs(), 60) + 1e-12)
    
    # Combine signals: interaction between conviction (pv_corr) and volatility-adjusted momentum
    # Result is a multi-layered signal that is more resilient than raw momentum
    combined_signal = ZSCORE(pv_corr * 0.5 + ZSCORE(vol_dampened_momentum) * 0.3 + ZSCORE(rsi_comp) * 0.2)
    
    return combined_signal