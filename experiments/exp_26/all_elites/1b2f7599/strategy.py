from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for vector calculations
    close = panel['close'].unstack('secid')
    open_price = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure pressure: (Close - VWAP) normalized cross-sectionally
    # Indicates intraday sell-side pressure or exhaustion
    pressure = ZSCORE((close - vwap) / (close + 1e-9))
    
    # 2. Volume-weighted return trend: short-term (10-day) momentum
    # ZSCORE ensures it doesn't overwhelm the pressure component
    vw_ret = ZSCORE(EMA(ret * vol, 10) / (EMA(vol, 10) + 1e-9))
    
    # 3. Overnight gap: (Open / Close_prev) - 1
    # Captures overnight news impact, independent of daytime microstructure
    gap = ZSCORE(open_price / (close.shift(1) + 1e-9) - 1)
    
    # 4. Integrate signals: Combine pressure, volume-weighted trend, and overnight gap
    # Weights are chosen to balance intraday and interday dynamics
    raw_alpha = -0.5 * pressure + 0.3 * vw_ret + 0.2 * gap
    
    # 5. Apply adaptive smoothing to reduce turnover churn
    # Increased window to 10 days to lower signal turnover penalty while maintaining signal IC
    return EMA(raw_alpha, 10)