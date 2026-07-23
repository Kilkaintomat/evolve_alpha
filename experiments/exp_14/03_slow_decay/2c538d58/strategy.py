from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, EMA, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw price, vwap, and turnover fields from the panel
    close = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    
    # 2. Calculate the intraday VWAP pressure (close-to-VWAP deviation)
    # A positive deviation shows strong intraday institutional buy-side pressure
    vwap_pressure = close / vwap.replace(0, np.nan) - 1.0
    
    # 3. Calculate risk-adjusted vwap pressure over a robust 42-day window
    # Dividing by standard deviation de-allocates volatile, speculative price spikes
    smooth_pressure = TS_MEAN(vwap_pressure, 42)
    volatility = TS_STD(close.pct_change(), 42)
    risk_adj_pressure = smooth_pressure / volatility.replace(0, np.nan)
    
    # 4. Compute the volume surge indicator (5-day over 42-day average turnover ratio)
    # This isolates recent abnormal volume spikes from baseline liquidity signatures
    turnover_surge = TS_MEAN(turnover, 5) / TS_MEAN(turnover, 42).replace(0, np.nan)
    
    # 5. Intersect both mechanisms: scale risk-adjusted pressure by the volume surge
    # This produces high absolute values only when strong risk-adjusted pressure is backed by heavy volume
    conditioned_signal = risk_adj_pressure * turnover_surge
    
    # 6. Apply cross-sectional RANK to normalize across assets and eliminate outliers
    rank_signal = RANK(conditioned_signal)
    
    # 7. Apply a 21-day EMA filter on ranks to dramatically reduce turnover
    # Slower signals survive RUONIA + 2% carry costs easily
    final_signal = EMA(rank_signal, 21)
    
    return final_signal