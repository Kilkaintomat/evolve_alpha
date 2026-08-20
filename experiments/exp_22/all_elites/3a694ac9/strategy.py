from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, TS_MAX, TS_MIN, TS_CORR, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # Microstructure: Corwin-Schultz spread proxy (high/low ratios)
    # This captures liquidity demand and transaction cost frictions
    # Using a 5-day window to remain responsive to microstructure shifts
    ratio = (np.log(h / lo) ** 2)
    spread = TS_MEAN(ratio, 5)
    
    # Liquidity shock: Abnormal volume relative to 60-day mean
    vol_ma = TS_MEAN(v, 60)
    abnormal_vol = v / vol_ma.replace(0.0, np.nan)
    
    # Combine microstructure spread with liquidity shocks
    # Correlation captures how spread behaves relative to abnormal volume changes
    # 5-day correlation provides higher responsive frequency than original 20-day
    signal = -1.0 * TS_CORR(RANK(spread), RANK(abnormal_vol), 5)
    
    # Final smooth: Keep the decay window short to preserve intraday signal
    # Using DECAYLINEAR(5) to manage turnover while maintaining ranking integrity
    return DECAYLINEAR(signal, 5)