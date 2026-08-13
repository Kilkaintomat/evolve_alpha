from __future__ import annotations
import pandas as pd
from helper import SCALE, TS_SUM, SHIFT, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into (begin x secid) wide frames for cross-sectional operations
    c = panel['close'].unstack('secid')
    adj = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Short-term reversal component (7-day window) to capture mean reversion
    # Using ZSCORE for stable cross-sectional distributions as suggested by turnover insights
    ret_7d = (adj - SHIFT(adj, 7)) / SHIFT(adj, 7)
    reversal_sig = -1.0 * ZSCORE(ret_7d)
    
    # 2. Microstructure liquidity component: Price impact (Return / Value turnover)
    # This captures the Amihud illiquidity effect, targeting microstructure frictions
    # Dividing return by daily value turnover (value/1e6) to normalize impact
    daily_ret = (adj - SHIFT(adj, 1)) / SHIFT(adj, 1)
    impact = daily_ret / (val / 1e6 + 0.1)
    liquidity_sig = ZSCORE(TS_SUM(impact, 20))
    
    # Combine signals: Reversal and liquidity-based price impact
    # Weighting tuned to prioritize persistence over high-frequency noise
    return 0.6 * reversal_sig + 0.4 * liquidity_sig