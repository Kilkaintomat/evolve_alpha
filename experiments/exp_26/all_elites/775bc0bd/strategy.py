from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_CORR, EMA, ZSCORE, TS_STD, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    adj_close = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    close_lag = close.shift(1)
    
    # 1. Price-Volume Correlation: microstructure conviction proxy (60d)
    price_ret = adj_close / adj_close.shift(1) - 1.0
    pv_corr = TS_CORR(price_ret, volume, 60)
    
    # 2. Overnight Gap Factor: captures non-trading hours behavior (20d)
    overnight_gap = np.log(open_px / close_lag.replace(0, np.nan))
    gap_signal = EMA(overnight_gap, 20)
    
    # 3. Volatility-Adjusted Momentum: captures trend (20d lookback, 60d vol scaling)
    ret20 = adj_close / adj_close.shift(20) - 1.0
    vol_adj_mom = ret20 / (TS_STD(ret20, 60) + 1e-9)
    
    # 4. Illiquidity: Amihud-style friction measure (120d median window)
    # Captures risk premia from liquidity constraints
    illiquidity = (ret.abs() / (value + 1e-9)).rolling(120).median()
    
    # 5. Composite Factor Synthesis
    # ZSCORE components to align scales and combine with microstructure signals
    raw_factor = ZSCORE(pv_corr) + ZSCORE(gap_signal) + ZSCORE(vol_adj_mom) + ZSCORE(RANK(illiquidity))
    
    # 6. Apply extended smoothing via DECAYLINEAR to minimize turnover penalty
    # A 60-day horizon forces structural persistence and lowers signal churn
    return DECAYLINEAR(raw_factor, 60)