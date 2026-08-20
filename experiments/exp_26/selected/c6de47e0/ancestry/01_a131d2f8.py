from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, SHIFT, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract close prices and returns for signal construction
    c = panel['close'].unstack('secid')
    r = panel['ret'].unstack('secid')
    
    # Use turnover to infer liquidity-weighted price momentum
    # Divide price return by turnover to identify significant price moves independent of liquidity
    # Adding a small epsilon prevents division by zero in illiquid bars
    turnover = panel['turnover'].unstack('secid')
    
    # Use 20-day mean return over 20-day volatility for a sharper volatility-adjusted momentum signal
    # This moves faster than 60-day recency signals reducing signal inertia
    momentum = TS_MEAN(r, 20) / (TS_STD(r, 20) + 1e-9)
    
    # Combine the momentum signal with a liquidity penalty
    # Stocks with high turnover relative to price impact are less likely to have persistent alpha
    # This hybridizes price momentum with microstructure context
    factor = momentum / (turnover + 1e-6)
    
    # Return the cross-sectional ranking to ensure beta-neutral book stability
    return RANK(factor)