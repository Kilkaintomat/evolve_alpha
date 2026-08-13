from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, TS_MEAN, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price and volume metrics
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    
    # Calculate volume-weighted price change (liquidity-sensitive signal)
    # Use 20-day horizon for consistency with trend discovery
    price_diff = c - SHIFT(c, 20)
    volume_weighted_momentum = v * price_diff
    
    # Calculate intraday return component (microstructure insight)
    intraday_ret = (c - o) / o
    
    # Combine signals: weight intraday activity against broader liquidity-momentum
    combined_signal = volume_weighted_momentum + (intraday_ret * v * 0.5)
    
    # Normalize by trailing volatility to suppress high-variance assets (risk-reduction)
    vol_scaled_signal = combined_signal / (TS_STD(combined_signal, 20) + 1e-9)
    
    # Use cross-sectional ZSCORE to stabilize the ranking and reduce extreme value impact
    return ZSCORE(vol_scaled_signal)