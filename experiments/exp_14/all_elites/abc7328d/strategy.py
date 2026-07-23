from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT, TS_STD, TS_MEAN, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw price, high, low, vwap, and turnover fields from the panel
    open_p = panel["open"].unstack("secid")
    close = panel["close"].unstack("secid")
    high = panel["high"].unstack("secid")
    low = panel["low"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    
    # 2. Compute scale-invariant overnight gap using the LOG difference of open and previous close
    prev_close = SHIFT(close, 1)
    overnight_gap = LOG(open_p / prev_close.replace(0, np.nan))
    
    # 3. Calculate institutional close-to-VWAP pressure
    # Deviation of close from VWAP shows intraday institutional buyer conviction
    vwap_pressure = close / vwap.replace(0, np.nan) - 1.0
    
    # 4. Parkinson-style volatility-adjusted intraday trend component
    # Uses the log range of high/low relative to rolling standard deviation to scale trends
    vol_ref = TS_STD(close, 80).replace(0, np.nan) 
    parkinson_range_pos = LOG(high / low.replace(0, np.nan)) * SIGN(close - open_p) / vol_ref
    
    # 5. Compute a stable volume surge modifier (5-day vs 80-day average turnover ratio)
    # Isolates recent abnormal volume trends from baseline liquidity signatures
    turnover_surge = TS_MEAN(turnover, 5) / TS_MEAN(turnover, 80).replace(0, np.nan)
    
    # 6. Smooth raw underlying signals individually using an 80-day DECAYLINEAR window
    # This filters time-series noise and reduces final cross-sectional ranking turnover
    smooth_gap = DECAYLINEAR(overnight_gap, 80)
    smooth_parkinson = DECAYLINEAR(parkinson_range_pos, 80)
    smooth_vwap_flow = DECAYLINEAR(vwap_pressure * turnover_surge, 80)
    
    # 7. Merge the smoothed components using equal-weight cross-sectional Z-scores
    # Summing Z-scores provides un-correlated, scale-free signal contributions
    combined_raw_signal = ZSCORE(smooth_gap) + ZSCORE(smooth_parkinson) + ZSCORE(smooth_vwap_flow)
    
    # 8. Compute the final cross-sectional RANK to isolate our high-conviction holdings
    final_rank = RANK(combined_raw_signal)
    
    return final_rank

def SIGN(x: pd.DataFrame) -> pd.DataFrame:
    # Helper to sign the intraday Parkinson volatility range
    return (x > 0).astype(float) - (x < 0).astype(float)