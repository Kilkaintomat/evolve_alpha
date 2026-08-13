from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data for liquidity-weighted signal construction
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    m = panel['value'].unstack('secid')
    
    # Calculate volume-weighted price deviation (VWAP-close spread)
    # This captures whether price exhaustion is backed by high trading activity
    # We normalize turnover volume to avoid scaling issues 
    turnover_ratio = panel['turnover'].unstack('secid')
    price_deviation = (vw - c) / (c + 1e-9)
    
    # Liquidity-conditioned signal: price deviation multiplied by volume turnover ratio
    # This forces the signal to react more strongly during high-liquidity reversals
    raw_signal = price_deviation * turnover_ratio
    
    # Smooth the signal using EMA to increase persistence and reduce turnover cost
    # A 10-day span balances signal decay with reduction in rank autocorrelation
    smoothed_signal = EMA(raw_signal, span=10)
    
    # Return the combined liquidity-flow signal for cross-sectional ranking
    return smoothed_signal