from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, ZSCORE, SLOPE_T, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking to wide format for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Idiosyncratic return using 90-bar beta-neutralization
    # This isolates firm-specific momentum from index-wide market beta
    beta = REGBETA(ret, mkt_ret, 90)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Continuous Macro-tilt: ZSCORE of the 60-day USDRUB trend
    # Replaces binary sign() with a continuous measure to avoid regime-switching shocks
    usdrub_trend = (usdrub / usdrub.shift(60) - 1.0).fillna(0)
    macro_tilt = ZSCORE(usdrub_trend)
    
    # 3. Trend Conviction (SLOPE/STD) with Amihud Illiquidity filter
    # Amihud liquidity: abs(ret) / value. High illiquidity penalizes trends that arise from shallow liquidity.
    amihud = (ret.abs() / (val + 1e-12)).rolling(60).mean()
    trend_conviction = SLOPE_T(resid_ret, 60) / (TS_STD(resid_ret, 60) + 1e-12)
    filtered_conviction = trend_conviction / (ZSCORE(amihud) + 2.0)
    
    # 4. Composite signal combining idiosyncratic trend, macro regime, and filtered conviction
    raw_signal = resid_ret * macro_tilt * filtered_conviction
    
    # 5. Smooth with a 120-bar EMA to maintain rank persistence but improve responsiveness
    # 120 bars balances the high turnover penalty with the need for recent performance tracking
    smoothed_signal = EMA(raw_signal, 120)
    
    # 6. Final cross-sectional normalization for book construction
    return RANK(smoothed_signal)