from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_CORR, ZSCORE, DECAYLINEAR, RANK, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    adj_close = panel['adj_close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure: Price-Volume Correlation (conviction proxy)
    # Measures institutional accumulation trends over a 60-day window
    pv_corr = TS_CORR(ret, volume, 60)
    
    # 2. Microstructure: Volatility Term Structure Proxy
    # Using High-Low range relative to Close to capture structural volatility shifts
    vol_proxy = (high - low) / (adj_close + 1e-9)
    vol_signal = ZSCORE(RANK(vol_proxy.rolling(20).mean()))
    
    # 3. Microstructure: Amihud-style Illiquidity
    # Captured via price impact per ruble, using 30-day median for faster response
    illiquidity = (ret.abs() / (value + 1e-9)).rolling(30).median()
    
    # 4. Momentum: Volatility-Adjusted Momentum
    # Normalized by 60d return volatility to ensure stability
    ret20 = adj_close / adj_close.shift(20) - 1.0
    vol_adj_mom = ret20 / (TS_STD(ret20, 60) + 1e-9)

    # 5. Composite Alpha Construction
    # Additive ZSCORE combination prevents any one component from dominating
    # Inclusion of vol_signal adds structural diversity to the alpha
    raw_factor = ZSCORE(pv_corr) + ZSCORE(vol_adj_mom) + ZSCORE(illiquidity) + vol_signal
    
    # 6. Apply DECAYLINEAR smoothing to maximize persistence
    # Using 60-day window to lower turnover and meet target constraints
    smoothed_signal = DECAYLINEAR(raw_factor, 60)
    
    # Normalize to cross-section for final robust ranking
    return ZSCORE(smoothed_signal)