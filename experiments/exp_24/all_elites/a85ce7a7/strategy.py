from __future__ import annotations
import pandas as pd
from helper import RANK, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data to compute liquidity-adjusted momentum
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Calculate raw momentum as the deviation of close from VWAP
    # This captures price pressure/liquidity gaps relative to the day's average
    mom = (c - vwap) / vwap
    
    # Volatility filter: use 20-day standard deviation of returns as a regime stabilizer
    vol = TS_STD(ret, 20)
    
    # Apply a conditional weight: if returns are negative, weight by inverse volatility
    # This dampens signals in high-vol/downside regimes, decreasing drawdown
    conditioned_signal = mom.where(ret >= 0, mom / (vol + 1e-6))
    
    # Apply DECAYLINEAR to smooth signal persistence and reduce turnover cost
    # This addresses the high signal density noted in the lineage statistics
    smoothed = DECAYLINEAR(conditioned_signal, 10)
    
    # Return the cross-sectional ranking to generate the signal
    return RANK(smoothed)