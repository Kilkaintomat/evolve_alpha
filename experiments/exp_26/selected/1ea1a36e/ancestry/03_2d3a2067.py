from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_CORR, EMA, ZSCORE, TS_STD, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    adj_close = panel['adj_close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Price-Volume Correlation: microstructure proxy for conviction
    # Measures how price moves in relation to volume over 60 days
    price_ret = adj_close / adj_close.shift(1) - 1.0
    pv_corr = TS_CORR(price_ret, volume, 60)
    
    # 2. Intraday Volatility Term Structure: captures microstructure information flow
    # Using relative range to differentiate from standard price momentum
    intra_vol = (high - low) / (close + 1e-9)
    vol_signal = RANK(intra_vol.rolling(60).mean())
    
    # 3. Volatility-Adjusted Momentum
    # Normalize return by 60d volatility to stabilize cross-sectional rank
    ret20 = adj_close / adj_close.shift(20) - 1.0
    vol_adj_mom = ret20 / (TS_STD(ret20, 60) + 1e-9)

    # 4. Amihud-style Illiquidity: capturing microstructure friction
    # Shortened window to 30 days to capture faster transitions in friction
    illiquidity = (ret.abs() / (value + 1e-9)).rolling(30).median()
    
    # 5. Composite Factor Synthesis
    # Combine components; use ZSCORE for stationarity and equal weighting
    raw_factor = ZSCORE(pv_corr) + ZSCORE(vol_signal) + ZSCORE(vol_adj_mom) + ZSCORE(illiquidity)
    
    # 6. Apply DECAYLINEAR smoothing to maximize persistence and lower turnover cost
    # Using 60-day window to significantly reduce churn and align with <10x target
    smoothed_signal = DECAYLINEAR(raw_factor, 60)
    
    # Final RANK ensures cross-sectional stationarity for B2 projection
    return RANK(smoothed_signal)