from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, TS_STD, EMA, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack dataframes for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # Calculate beta-residual return to isolate stock-specific alpha from market exposure
    beta = REGBETA(ret, mkt_ret, 250).shift(1)
    residual_ret = ret - beta * mkt_ret

    # Microstructure component: VWAP Pressure (Close vs VWAP) to capture liquidity-driven reversals
    # Inverse sign to exploit mean reversion behavior common in microstructure
    pressure = -(c - vwap) / (c + 1e-6)

    # Momentum component: 20-day EMA of residual returns
    # Residualization ensures the momentum is not just picking up beta
    mom = EMA(residual_ret, 20)

    # Liquidity-weighted normalization: penalize illiquidity to reduce rank-noise
    # Use RANK-based Amihud as a cross-sectional weight
    amihud = RANK(ret.abs() / (val + 1e-6))
    
    # Composite signal: Combine reversal pressure and residual momentum
    # ZSCORE keeps the distribution stable across the cross-section
    raw_signal = ZSCORE(mom) + ZSCORE(pressure)
    
    # Apply liquidity-based penalty to the signal to reduce impact of outliers
    factor = raw_signal * (1.0 - amihud)
    
    # Apply 5-day decay to improve responsiveness and reduce turnover churn
    # This window is shortened to capture short-term microstructure alpha efficiently
    return DECAYLINEAR(factor, 5)