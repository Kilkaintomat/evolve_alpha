from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, EMA, TS_MEAN, TS_STD, SHIFT, DECAYLINEAR, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract necessary price and volume metrics from the panel
    adj_close = panel["adj_close"].unstack("secid")
    open_p = panel["open"].unstack("secid")
    close = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    
    # 2. Calculate the intraday VWAP pressure (close-to-VWAP deviation)
    # A positive deviation shows strong intraday institutional buy-side pressure
    vwap_pressure = close / vwap.replace(0, np.nan) - 1.0
    
    # 3. Incorporate overnight-gap reaction of the assets to capture pricing jumps
    prev_close = SHIFT(close, 1)
    overnight_gap = (open_p - prev_close) / prev_close.replace(0, np.nan)
    
    # 4. Integrate intraday range relative position scaled by trailing 42-day volatility
    vol_ref = TS_STD(close, 42).replace(0, np.nan)
    intraday_range_pos = (close - open_p) / vol_ref
    
    # 5. Combine flow components into a multidimensional pressure score
    total_pressure = ZSCORE(vwap_pressure) + ZSCORE(overnight_gap) + ZSCORE(intraday_range_pos)
    
    # 6. Compute turnover surge to capture institutional attention peaks (10-day vs 63-day benchmark)
    turnover_surge = TS_MEAN(turnover, 10) / TS_MEAN(turnover, 63).replace(0, np.nan)
    
    # 7. Create a continuous, volatility-normalized trend indicator to replace the rigid SIGN(DELTA)
    # This provides smooth rank confidence based on medium-term price trajectory
    price_momentum = DELTA(adj_close, 42) / TS_STD(adj_close, 42).replace(0, np.nan)
    
    # 8. Intersect pressure, turnover surge, and continuous trend direction
    # Conditioning the signal on volume spikes during positive trends screens out panic selling
    combined_raw_signal = total_pressure * turnover_surge * price_momentum
    
    # 9. Smooth the raw signal using a 21-day EMA to filter daily noise and ensure low portfolio turnover
    # Done BEFORE ranking to prevent rank-distortion over time
    smooth_raw_signal = EMA(combined_raw_signal, 21)
    
    # 10. Generate final cross-sectional rankings
    return RANK(smooth_raw_signal)