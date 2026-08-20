from __future__ import annotations
import pandas as pd
from helper import SHIFT, TS_STD, CORR, EMA, SCALE
from seed_pools.ops import SMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primary components for alpha construction
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Calculate relative price position as a more effective mean-reversion indicator
    range_val = ((c - l) / (h - l + 1e-9))
    
    # Capture intraday range pressure, smoothed over 30 days to reduce churn
    alpha_base = SMA_CN(range_val, 30, 2)
    
    # Complement with price-volume interaction: correlation of absolute price moves with volume
    # This filters out low-conviction range moves
    pv_corr = CORR(c, v, 20)
    
    # Integrate, scale, and scale by trailing return volatility to normalize risk
    factor = alpha_base * pv_corr
    vol_norm = TS_STD(ret, 20)
    
    # Final signal smoothing via EMA to ensure stable rankings and lower turnover
    res = EMA(factor / (vol_norm + 1e-12), 10)
    
    # Use SCALE to ensure cross-sectional neutrality for the long-only book
    return SCALE(res)