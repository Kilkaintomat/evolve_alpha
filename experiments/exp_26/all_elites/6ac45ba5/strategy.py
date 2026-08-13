from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_CORR, EMA, ZSCORE, TS_STD, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    adj_close = panel['adj_close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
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

    # 4. Amihud-style Illiquidity: capturing microstructure friction
    # Higher illiquidity often predicts higher future risk-adjusted returns
    illiquidity = (ret.abs() / (value + 1e-9)).rolling(60).median()
    
    # 5. Composite Factor Synthesis
    # Combine price-volume correlation, gap dynamics, vol-adj momentum, and illiquidity
    # ZSCORE ensures each component contributes equally without unit bias
    raw_factor = ZSCORE(pv_corr) + ZSCORE(gap_signal) + ZSCORE(vol_adj_mom) + ZSCORE(illiquidity)
    
    # 6. Apply DECAYLINEAR smoothing to maximize persistence and lower turnover cost
    # DECAYLINEAR (20) provides more structural decay than EMA(10), reducing churn
    smoothed_signal = DECAYLINEAR(raw_factor, 20)
    
    return smoothed_signal