from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, TS_CORR, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price and volume data
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # Calculate liquidity-adjusted return momentum to capture structural shifts
    # Using 20-bar horizon to balance signal persistence and responsiveness
    ret = c.pct_change(20)
    
    # Calculate volume-price correlation to identify institutional flow presence
    # Extending correlation window to 40 bars to filter transient noise
    flow_signal = TS_CORR(c, v, 40)
    
    # Calculate Parkinson volatility to normalize for cross-sectional risk
    # Range-based volatility (high/low) is a robust proxy for intraday price movement
    parkinson_vol = TS_MEAN((h / l).apply(lambda x: x**2), 20)
    
    # Construct composite signal: Momentum adjusted by flow correlation and volatility
    # Rank ensures cross-sectional stability across the 50-name universe
    raw_signal = RANK(ret * flow_signal) / (parkinson_vol + 1e-9)
    
    # Apply DECAYLINEAR to smooth the signal temporally and reduce turnover
    # This reduces churn, directly mitigating the turnover regularizer penalty
    return DECAYLINEAR(raw_signal, 20)