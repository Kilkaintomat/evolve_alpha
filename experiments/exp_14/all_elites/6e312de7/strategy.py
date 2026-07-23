from __future__ import annotations

import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, TS_STD, SHIFT, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- 1. DATA EXTRACTION ---
    # unstack the required historical data matrices to wide format (begin x secid)
    open_p = panel["open"].unstack("secid")
    close = panel["close"].unstack("secid")
    adj_close = panel["adj_close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    
    # --- 2. MULTI-DIMENSIONAL FLOW PRESSURE SIGNATURES ---
    # Intraday VWAP pressure: measures where the close sits relative to the execution average
    vwap_pressure = close / vwap.replace(0, np.nan) - 1.0
    
    # Overnight gap reaction: captures overnight sentiment shifts
    prev_close = SHIFT(close, 1)
    overnight_gap = (open_p - prev_close) / prev_close.replace(0, np.nan)
    
    # Intraday position relative to volatility: scales current intraday range by medium-term price standard deviation
    vol_ref = TS_STD(close, 42).replace(0, np.nan)
    intraday_range_pos = (close - open_p) / vol_ref
    
    # Merge the pressure components using ZSCORE to make them comparable
    total_pressure = ZSCORE(vwap_pressure) + ZSCORE(overnight_gap) + ZSCORE(intraday_range_pos)
    
    # --- 3. TREND DIRECTION AND VOLUME CONDITIONING ---
    # Continuous medium-term trend direction indicator (using 42 days to represent 2 months of trading)
    # We use a linear decay of price differences to get a smooth and continuous direction signal
    trend_strength = DECAYLINEAR(adj_close / SHIFT(adj_close, 1) - 1.0, 42)
    
    # Volume surge indicator: measures recent 5-day liquidity compared to the 63-day medium-term baseline
    # Isolates abnormal trading activity and institutional attention
    turnover_surge = TS_MEAN(turnover, 5) / TS_MEAN(turnover, 63).replace(0, np.nan)
    
    # Condition the pressure signals: we scale the total pressure with trend strength and volume surge
    # High positive signals will require positive trend, strong intraday pressure, and high volume validation
    conditioned_flow = total_pressure * trend_strength * turnover_surge
    
    # --- 4. PRE-RANK SMOOTHING AND NORMALIZATION ---
    # Smooth the raw continuous signals BEFORE ranking to prevent rank-distortion effects over time
    # This matches the insight 'turnover_reduction' to decrease transaction costs without losing trend quality
    smooth_flow = EMA(conditioned_flow, 21)
    
    # Final cross-sectional ranking to produce the alpha factor
    return RANK(smooth_flow)