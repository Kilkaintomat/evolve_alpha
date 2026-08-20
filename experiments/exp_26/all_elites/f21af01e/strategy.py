from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_CORR, EMA, ZSCORE, RANK, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    adj_close = panel['adj_close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close_lag = close.shift(1)
    
    # 1. Price-Volume Correlation: microstructure proxy for conviction
    price_ret = adj_close / adj_close.shift(1) - 1.0
    pv_corr = TS_CORR(price_ret, volume, 60)
    
    # 2. Overnight Gap Factor: captures intraday versus overnight behavior
    overnight_gap = np.log(open_px / close_lag.replace(0, np.nan))
    gap_signal = EMA(overnight_gap, 20)
    
    # 3. Volatility-Adjusted Momentum
    ret20 = adj_close / adj_close.shift(20) - 1.0
    vol_adj_mom = ret20 / (TS_STD(ret20, 60) + 1e-9)

    # 4. Amihud-style Illiquidity: capturing microstructure friction
    illiquidity = (ret.abs() / (value + 1e-9)).rolling(30).median()
    
    # 5. Volatility Term Structure: Normalized Range (High-Low / Close)
    # Captures intraday volatility regimes to differentiate from pure momentum.
    vol_range = (high - low) / close
    
    # 6. Composite Factor Synthesis using RANK-based weights
    # Using rank ensures components with different scales contribute equally without outlier bias.
    raw_factor = RANK(pv_corr) + RANK(gap_signal) + RANK(vol_adj_mom) + RANK(illiquidity) + RANK(vol_range)
    
    # 7. Apply DECAYLINEAR smoothing to maximize persistence and lower turnover cost
    # DECAYLINEAR provides structural decay, reducing churn compared to simple EMA.
    smoothed_signal = DECAYLINEAR(raw_factor, 30)
    
    return smoothed_signal