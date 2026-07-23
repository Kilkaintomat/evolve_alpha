from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, EMA, TS_MEAN, TS_STD, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw price, vwap, and turnover fields from the panel
    open_p = panel["open"].unstack("secid")
    close = panel["close"].unstack("secid")
    high = panel["high"].unstack("secid")
    low = panel["low"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    
    # 2. Calculate the intraday VWAP pressure (close-to-VWAP deviation)
    # A positive deviation shows strong intraday institutional buy-side pressure
    vwap_pressure = close / vwap.replace(0, np.nan) - 1.0
    
    # 3. Incorporate overnight-gap reaction of the assets
    # Prevents missing early morning sentiment shifts
    prev_close = SHIFT(close, 1)
    overnight_gap = (open_p - prev_close) / prev_close.replace(0, np.nan)
    
    # 4. Integrate intraday range relative position (high-low range location of close)
    # Replacing the raw volatile denominator with a rolling close standard deviation to stabilize regimes
    vol_ref = TS_STD(close, 42).replace(0, np.nan)
    intraday_range_pos = (close - open_p) / vol_ref
    
    # 5. Combine the three flow signatures into a robust multidimensional pressure signal
    total_pressure = ZSCORE(vwap_pressure) + ZSCORE(overnight_gap) + ZSCORE(intraday_range_pos)
    
    # 6. Smooth the total pressure indicator and normalize by volatility rankings
    smooth_pressure = TS_MEAN(total_pressure, 42)
    vol_rank = RANK(TS_STD(close.pct_change(), 42))
    risk_adj_pressure = smooth_pressure / vol_rank.replace(0, np.nan)
    
    # 7. Compute the volume surge indicator (5-day over 42-day average turnover ratio)
    # This isolates recent abnormal volume spikes from baseline liquidity signatures
    turnover_surge = TS_MEAN(turnover, 5) / TS_MEAN(turnover, 42).replace(0, np.nan)
    
    # 8. Intersect both mechanisms: scale risk-adjusted pressure by the volume surge
    # This produces high absolute values only when strong risk-adjusted pressure is backed by heavy volume
    conditioned_signal = risk_adj_pressure * turnover_surge
    
    # 9. Apply cross-sectional RANK to normalize across assets and eliminate outliers
    rank_signal = RANK(conditioned_signal)
    
    # 10. Apply a 21-day EMA filter on ranks to dramatically reduce turnover
    # Slower signals survive RUONIA + 2% carry costs easily
    final_signal = EMA(rank_signal, 21)
    
    return final_signal