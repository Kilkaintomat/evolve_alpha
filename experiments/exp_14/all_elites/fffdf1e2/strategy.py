from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT, TS_STD, TS_MEAN, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw price, high, low, vwap, value (ruble turnover), and turnover fields
    open_p = panel["open"].unstack("secid")
    close = panel["close"].unstack("secid")
    adj_close = panel["adj_close"].unstack("secid")
    high = panel["high"].unstack("secid")
    low = panel["low"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    value = panel["value"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    
    # 2. Compute scale-invariant overnight gap using the LOG difference of open and previous close
    prev_close = SHIFT(close, 1)
    overnight_gap = LOG(open_p / prev_close.replace(0, np.nan))
    
    # 3. Calculate institutional close-to-VWAP pressure
    vwap_pressure = close / vwap.replace(0, np.nan) - 1.0
    
    # 4. Parkinson-style volatility-adjusted intraday trend component scaled by volatility reference
    vol_ref = TS_STD(close, 80).replace(0, np.nan) 
    parkinson_range_pos = LOG(high / low.replace(0, np.nan)) * SIGN(close - open_p) / vol_ref
    
    # 5. Compute a stable volume surge modifier (5-day vs 80-day average turnover ratio)
    turnover_surge = TS_MEAN(turnover, 5) / TS_MEAN(turnover, 80).replace(0, np.nan)
    
    # 6. Amihud Illiquidity Ratio (Absolute Daily Return over Ruble Turnover Value)
    daily_ret = LOG(adj_close / SHIFT(adj_close, 1).replace(0, np.nan))
    amihud_raw = daily_ret.abs() / value.replace(0, np.nan)
    amihud = TS_MEAN(amihud_raw, 21)
    
    # 7. Stepwise normalization of components to align scales and remove short-term noise
    # ZSCORE the components BEFORE interaction to avoid outlier distortion
    norm_gap = ZSCORE(overnight_gap)
    norm_parkinson = ZSCORE(parkinson_range_pos)
    norm_vwap = ZSCORE(vwap_pressure)
    norm_surge = ZSCORE(turnover_surge)
    norm_amihud = ZSCORE(amihud)
    
    # 8. Create robust interaction signals with matched scales
    # Interaction 1: Volume-conditioned VWAP flow (Z-score multiplication)
    vwap_flow_signal = norm_vwap * norm_surge
    
    # Interaction 2: Illiquidity premium on overnight information gap
    illiquidity_gap_signal = norm_gap * norm_amihud
    
    # 9. Individual DECAYLINEAR smoothing (80 days) to filter high-frequency noise and lower turnover
    smooth_vwap_flow = DECAYLINEAR(vwap_flow_signal, 80)
    smooth_parkinson = DECAYLINEAR(norm_parkinson, 80)
    smooth_illiquidity_gap = DECAYLINEAR(illiquidity_gap_signal, 80)
    
    # 10. Final scale-free signal combination
    combined_raw_signal = ZSCORE(smooth_vwap_flow) + ZSCORE(smooth_parkinson) + ZSCORE(smooth_illiquidity_gap)
    
    # 11. Return cross-sectional rank
    final_rank = RANK(combined_raw_signal)
    
    return final_rank

def SIGN(x: pd.DataFrame) -> pd.DataFrame:
    # Helper to sign the direction of intraday ranges
    return (x > 0).astype(float) - (x < 0).astype(float)