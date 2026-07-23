from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, EMA, TS_MEAN, TS_STD, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Unstack raw price, vwap, and turnover fields from the daily panel
    open_p = panel["open"].unstack("secid")
    close = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    
    # 2. Intraday institutional VWAP pressure: close-to-vwap deviation
    vwap_pressure = close / vwap.replace(0, np.nan) - 1.0
    
    # 3. Overnight-gap sentiment measure to prevent missing morning reaction
    prev_close = SHIFT(close, 1)
    overnight_gap = (open_p - prev_close) / prev_close.replace(0, np.nan)
    
    # 4. Intraday range position scaled by a robust 63-day standard deviation
    # Extended window to 63 to better align with quarterly structural regimes
    vol_ref = TS_STD(close, 63).replace(0, np.nan)
    intraday_range_pos = (close - open_p) / vol_ref
    
    # 5. Combine price-pressure signatures using ZSCORE
    total_pressure = ZSCORE(vwap_pressure) + ZSCORE(overnight_gap) + ZSCORE(intraday_range_pos)
    
    # 6. Apply EMA smoothing on raw pressure prior to RANKing to avoid ranking distortion
    # This addresses the [turnover_reduction] beneficial insight
    smooth_pressure = EMA(total_pressure, 21)
    
    # 7. Divide by a 63-day volatility rank to adjust for structural asset risk
    vol_rank = RANK(TS_STD(close.pct_change(), 63))
    risk_adj_pressure = smooth_pressure / vol_rank.replace(0, np.nan)
    
    # 8. Filter based on volume support using 5-day vs 63-day relative turnover ratio
    turnover_surge = TS_MEAN(turnover, 5) / TS_MEAN(turnover, 63).replace(0, np.nan)
    conditioned_signal = risk_adj_pressure * turnover_surge
    
    # 9. Final single cross-sectional RANK on the smoothed and volume-conditioned signal
    return RANK(conditioned_signal)