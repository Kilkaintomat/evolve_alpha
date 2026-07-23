from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, EMA, TS_MEAN, TS_STD, SHIFT, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw price and turnover fields from the panel
    open_p = panel["open"].unstack("secid")
    close = panel["close"].unstack("secid")
    adj_close = panel["adj_close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    
    # 2. Calculate the intraday VWAP pressure (close-to-VWAP deviation)
    # Measures institutional accumulation/distribution pressure
    vwap_pressure = close / vwap.replace(0, np.nan) - 1.0
    
    # 3. Incorporate overnight-gap reaction of the assets
    # Prevents missing early morning sentiment shifts
    prev_close = SHIFT(close, 1)
    overnight_gap = (open_p - prev_close) / prev_close.replace(0, np.nan)
    
    # 4. Integrate intraday range position stabilized by rolling volatility
    # Prevents extreme outlier days from skewing calculations
    vol_ref_63 = TS_STD(close, 63).replace(0, np.nan)
    intraday_range_pos = (close - open_p) / vol_ref_63
    
    # 5. Combine price flow signatures into a robust multidimensional pressure signal
    total_pressure = ZSCORE(vwap_pressure) + ZSCORE(overnight_gap) + ZSCORE(intraday_range_pos)
    
    # 6. Compute a continuous volatility-neutralized medium-term trend signature (63 days)
    # Replaces the unstable discrete SIGN trend from Parent 2 with continuous confidence
    trend_delta = DELTA(adj_close, 63)
    trend_vol = TS_STD(adj_close, 63).replace(0, np.nan)
    continuous_trend = trend_delta / trend_vol
    
    # 7. Compute the volume surge indicator (10-day over 63-day average turnover ratio)
    # This isolates recent abnormal volume spikes from baseline liquidity signatures
    turnover_surge = TS_MEAN(turnover, 10) / TS_MEAN(turnover, 63).replace(0, np.nan)
    
    # 8. Intersect flow, trend, and volume indicators
    # Condition the price pressure and continuous trend on the volume surge
    combined_raw_signal = total_pressure * continuous_trend * turnover_surge
    
    # 9. Apply EMA smoothing on the raw signal PRIOR to ranking
    # Preserves cross-sectional predictive quality while reducing execution turnover
    smooth_raw_signal = EMA(combined_raw_signal, 30)
    
    # 10. Apply cross-sectional RANK to output the final factor ranking
    final_signal = RANK(smooth_raw_signal)
    
    return final_signal