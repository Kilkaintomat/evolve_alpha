from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting necessary components: prices for gap calculation and volume/ret for liquidity
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Overnight gap return: (Open - PrevClose) / PrevClose
    # Captures microstructure friction not reflected in daily range
    gap = (o / c.shift(1)) - 1.0
    
    # 2. Amihud liquidity approximation: Value / abs(Daily Return)
    # Lower Amihud means higher liquidity; used for inverse weighting
    amihud = val / (ret.abs() + 1e-9)
    
    # 3. Microstructure signal: Interaction of gap and liquidity
    # We look for stocks where high gap returns occur despite liquidity frictions
    # Sign flip targets mean reversion of overnight noise
    raw_signal = RANK(gap) * RANK(amihud).replace(np.nan, 0)

    # 4. Momentum-based divergence: Compare 5-day return to broader volume trend
    # Captures short-term price-volume divergence
    mom_div = RANK(ret.rolling(5).mean()) / (RANK(val.rolling(20).mean()) + 1e-9)

    # 5. Composite Ranking and Smoothing
    # Use rank-based decay linear to bound the signal and control turnover
    # 5-bar lookback targets faster decay horizon than the previous 10-bar EMA
    combined = RANK(raw_signal) - RANK(mom_div)
    factor = RANK(DECAYLINEAR(combined, 5))
    
    return factor