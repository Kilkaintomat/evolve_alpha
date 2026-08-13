from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SCALE, ZSCORE, TS_SUM, TS_MEAN, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting core price/volume data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure component: VWAP-to-Close ratio
    # Captures intraday pressure: high vwap-to-close suggests buying pressure/distribution
    vwap_dev = (vw / c) - 1.0
    
    # 2. Amihud liquidity component
    # Exploits the fact that return impact per unit volume is a persistent anomaly
    amihud = np.abs(ret) / (val + 1e-6)
    
    # 3. Short-term mean reversion (7-day)
    # Keeps the effective reversal mechanism but Z-scores to stabilize cross-section
    reversion = ZSCORE(TS_SUM(c, 7) / 7 - c)
    
    # 4. Combining signals using a normalized blend
    # Using ZSCORE instead of SCALE to enforce consistent cross-sectional distribution
    # and reduce turnover compared to purely rank-based scaling
    factor = 0.5 * ZSCORE(vwap_dev) + 0.3 * ZSCORE(amihud) + 0.2 * reversion
    
    return factor