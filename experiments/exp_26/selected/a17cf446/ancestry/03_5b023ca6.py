from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_CORR, EMA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    adj_close = panel['adj_close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    close_lag = close.shift(1)
    
    # 1. Price-Volume Correlation: microstructure proxy for conviction
    # Measures how price moves in relation to volume over 60 days
    price_ret = adj_close / adj_close.shift(1) - 1.0
    pv_corr = TS_CORR(price_ret, volume, 60)
    
    # 2. Overnight Gap Factor: captures intraday versus overnight microstructure behavior
    # Log return from close to open, smoothed to reduce noise
    overnight_gap = np.log(open_px / close_lag.replace(0, np.nan))
    gap_signal = EMA(overnight_gap, 20)
    
    # 3. Volatility-Adjusted Momentum
    # Normalize return by 60d volatility to stabilize cross-sectional rank
    ret20 = adj_close / adj_close.shift(20) - 1.0
    vol_adj_mom = ret20 / (TS_STD(ret20, 60) + 1e-9)
    
    # 4. Composite Factor Synthesis
    # Combine price-volume correlation, gap dynamics, and volatility-adjusted momentum
    # We use ZSCORE to ensure each component contributes equally to the final ranking
    raw_factor = ZSCORE(pv_corr) + ZSCORE(gap_signal) + ZSCORE(vol_adj_mom)
    
    # Return the smoothed final signal to minimize turnover and maximize consistency
    return EMA(raw_factor, 10)