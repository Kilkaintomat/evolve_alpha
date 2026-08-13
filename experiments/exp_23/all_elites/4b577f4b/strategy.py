from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to wide format for cross-sectional operations.
    # Using adj_close for momentum and returns to account for corporate actions.
    close = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Price-Volume interplay: identify mean-reversion pressure relative to VWAP.
    # This captures microstructure inefficiencies where price drifts away from the daily mean.
    pressure = (close - vwap) / (vwap + 1e-9)
    
    # 2. Smooth the signal using a 40-bar DECAYLINEAR to reduce churn and increase autocorrelation.
    # This addresses the high turnover of the previous quantile-based approach.
    smooth_pressure = DECAYLINEAR(pressure, 40)
    
    # 3. Incorporate USDRUB trend as macro-conditioning to reduce style crowding.
    # We use a 20-day trend of USDRUB to rotate the signal orientation.
    usdrub_trend = (usdrub / usdrub.shift(20) - 1)
    macro_bias = smooth_pressure * usdrub_trend
    
    # 4. Beta-neutralize the factor to ensure the ranking reflects stock-specific skill.
    # REGBETA uses a trailing 252-bar window to ensure stable beta estimation.
    beta = REGBETA(macro_bias, mkt_ret, 252)
    factor = macro_bias - beta.shift(1) * mkt_ret
    
    return factor