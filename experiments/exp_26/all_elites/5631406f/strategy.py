from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_STD, ZSCORE, CORR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price and volume components
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    c_prev = c.shift(1)
    
    # 1. Overnight Gap metric: Log return from previous close to current open
    # Captures non-continuous price movement overnight, distinct from intraday momentum
    gap = np.log(o / c_prev)
    
    # 2. Intraday Trend Proxy: Log return from open to current close
    # Isolates intraday behavior, reducing reliance on simple long-term momentum
    intraday = np.log(c / o)
    
    # 3. Microstructure Conviction: Volume-Price return correlation
    # Higher correlation suggests informed trading (flow conviction)
    # Compute rolling correlation between daily returns and volume
    ret = c / c_prev - 1.0
    conviction = CORR(ret, v, 40)
    
    # 4. Volatility Normalization: Use 20-day trailing STD of returns
    # Dampen the signal in high-volatility environments to improve recency-weighted Sharpe
    vol_damp = TS_STD(ret, 20)
    
    # 5. Composite Mechanism: Combine overnight gaps with intraday conviction
    # Interaction: (gap + intraday) * conviction / volatility_scaling
    # Using decaying average for the gap/intraday trend improves persistence
    trend = EMA(gap + intraday, 10)
    combined = (trend * conviction) / (vol_damp + 1e-6)
    
    # Return ZSCORE to standardize the cross-sectional ranking
    # Using ZSCORE ensures the factor is relative to the current universe pool
    return ZSCORE(combined)