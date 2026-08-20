from __future__ import annotations
import pandas as pd
from helper import RANK, DELTA, TS_CORR, LOG, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel components for microstructure analysis
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # Calculate Conviction: Volume factor relative to 60-day mean context
    # Higher values indicate stronger institutional conviction or liquidity shocks
    vol_ma = TS_MEAN(v, 60)
    abnormal_vol = v / vol_ma.replace(0.0, float('nan'))
    
    # Core Reversal Components: Log-volume change and intraday return
    a = RANK(DELTA(LOG(v), 2))
    b = RANK((c - o) / o)
    
    # Base signal: 20-day correlation captures persistent microstructure patterns
    # Scaled by abnormal volume to focus on high-conviction liquidity events
    raw_signal = -1.0 * TS_CORR(a, b, 20) * abnormal_vol
    
    # Smooth final signal using DECAYLINEAR to ensure low turnover and persistence
    # 20-day decay matches the signal horizon to minimize turnover regularizer penalty
    return DECAYLINEAR(raw_signal, 20)