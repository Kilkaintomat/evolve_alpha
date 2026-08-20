from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, TS_CORR, ZSCORE, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume for feature engineering
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate liquidity shock using relative volume (3-day window for reactivity)
    v_ma = TS_MEAN(v, 3)
    rel_vol = v / v_ma.replace(0.0, np.nan)
    
    # Calculate Corwin-Schultz-like spread proxy for microstructure efficiency
    spread = (h / lo) - 1.0
    
    # Generate raw signal based on liquidity-adjusted microstructure anomaly
    # We correlate the spread with relative volume to identify liquidity-driven price distortion
    raw_signal = TS_CORR(RANK(spread), RANK(rel_vol), 5)
    
    # Market neutralization: remove systemic beta exposure to focus on idiosyncratic residual alpha
    # Beta is estimated and applied with 1-bar lag to avoid lookahead
    beta = REGBETA(raw_signal, mkt_ret, 252).shift(1)
    neutral_signal = raw_signal - beta * mkt_ret
    
    # Apply EMA smoothing to reduce daily reweighting churn and improve stability
    # Window of 10 provides a balance between responsiveness and turnover reduction
    smoothed_signal = EMA(neutral_signal, 10)
    
    # Return ZSCORE to ensure cross-sectional comparability and standardized tails
    return ZSCORE(smoothed_signal)