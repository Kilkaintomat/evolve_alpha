from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide matrices for vector operations
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Overnight Gap Signal: Captures sentiment at the market open
    # Use EMA(30) to smooth out transitory noise and reduce turnover
    gap = np.log(open_px / close.shift(1).replace(0, np.nan))
    gap_signal = EMA(gap, 30)
    
    # 2. Intraday Price Pressure: Mean reversion of close vs daily VWAP
    # Stocks trading significantly above/below VWAP often revert intraday
    pressure = (close / vwap) - 1.0
    
    # 3. Volatility Normalization: Inverse scaling by recent return volatility
    # This prevents high-volatility names from dominating the cross-section
    vol_scaler = 1.0 / (TS_STD(ret, 20) + 1e-6)
    
    # 4. Composite Factor Synthesis
    # Combine the gap trend and the pressure mean-reversion with volatility dampening
    raw_signal = (gap_signal - 0.5 * pressure) * vol_scaler
    
    # 5. Final Cross-Sectional Normalization
    # ZSCORE ensures the factor is stable for the B2 projection
    return ZSCORE(raw_signal)