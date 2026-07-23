from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, SIGN, TS_MEAN, TS_SUM, EMA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract price, volume, and value fields
    px_close = panel["adj_close"].unstack("secid")             # Скорректированная цена закрытия
    px_open = panel["open"].unstack("secid")                   # Цена открытия текущего дня
    px_vwap = panel["vwap"].unstack("secid")                   # VWAP дня
    turnover = panel["turnover"].unstack("secid")               # Оборачиваемость (volume / shares)
    val = panel["value"].unstack("secid")                       # Рублевый оборот (value)
    
    # 2. Decompose returns into overnight (gap), intraday (intra), and institutional pressure (close vs vwap)
    prev_close = SHIFT(px_close, 1)
    gap_ret = (px_open - prev_close) / prev_close.fillna(1.0)
    intra_ret = (px_close - px_open) / px_open.fillna(1.0)
    
    # VWAP pressure: positive when close > vwap, showing strong institutional close-of-day demand
    vwap_pressure = (px_close - px_vwap) / px_vwap.fillna(1.0)
    
    # 3. Calculate signed flows with multiple institutional components
    # Institutions drive gap/open and late-day close-vs-vwap pressure
    flow_sign = SIGN(gap_ret * 1.0 + intra_ret * 0.5 + vwap_pressure * 1.5)
    signed_flow = flow_sign * turnover.fillna(0.0)
    
    # 4. Use a rolling window sum of flows instead of an indefinite cumsum
    # This stabilizes the historical drift and limits noise propagation
    flow_trend = TS_SUM(signed_flow, 63)
    
    # 5. Measure Amihud illiquidity over a stable 63-day period
    abs_ret = (px_close - prev_close).abs() / prev_close.fillna(1.0)
    amihud = TS_MEAN(abs_ret / val.replace(0.0, np.nan), 63)
    
    # 6. Normalize components BEFORE multiplication to prevent outlier distortion
    # Cross-sectional rank of both properties makes the interaction scale-neutral
    norm_trend = ZSCORE(flow_trend)
    norm_amihud = ZSCORE(amihud.fillna(0.0))
    
    # High flow trend combined with high illiquidity indicates massive hidden demand pressure
    factor = norm_trend * norm_amihud
    
    # 7. Apply EMA smoothing to minimize portfolio turnover and transaction friction
    smooth_factor = EMA(factor, 40) 
    
    # Return continuous cross-sectional ranking
    return RANK(smooth_factor)