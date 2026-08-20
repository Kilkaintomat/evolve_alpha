from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_CORR, EMA, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data and unstack for cross-sectional operations
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # Calculate daily price returns and log volume growth for P/V interplay
    price_ret = c / SHIFT(c, 1)
    log_vol_growth = np.log(v / SHIFT(v, 1) + 1.0)
    
    # Use a longer 60-day window to improve stability and persistence
    # vs the previous saturated 30-day signal
    pv_corr = TS_CORR(price_ret, log_vol_growth, 60)
    
    # Calculate abnormal volume to filter by liquidity confirm
    # Abnormal volume is ratio of current volume to recent 60-day baseline
    vol_baseline = EMA(v, 60)
    abnormal_vol = v / (vol_baseline + 1e-9)
    
    # Condition the correlation signal by abnormal trading activity
    # This ensures only high-conviction momentum/reversal patterns are ranked
    factor = pv_corr * abnormal_vol
    
    # Return the wide factor (begin x secid)
    return factor