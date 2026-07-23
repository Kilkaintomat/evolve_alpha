from __future__ import annotations

import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT, TS_STD, TS_MEAN, LOG, SIGN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract core price, volume, and turnover fields from the panel
    c = panel["adj_close"].unstack("secid")
    o = panel["open"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    ret = panel["ret"].unstack("secid")

    # 2. Volatility-scaled Overnight Gap (Microstructure Refinement)
    # We divide the log price gap by the 21-day trailing volatility of daily returns to prevent regime dominance
    prev_c = SHIFT(c, 1)
    overnight_gap = LOG(o) - LOG(prev_c.replace(0, np.nan))
    vol_ret_21 = TS_STD(ret, 21).replace(0, np.nan)
    scaled_overnight_gap = overnight_gap / vol_ret_21
    overnight_component = ZSCORE(scaled_overnight_gap)

    # 3. Scale-Aligned VWAP Pressure and Turnover Interaction
    # We Z-score both components individually before multiplying to align their scales
    vwap_pressure = (c - vwap) / vwap.replace(0, np.nan)
    turnover_surge = TS_MEAN(turnover, 5) / TS_MEAN(turnover, 63).replace(0, np.nan)
    aligned_vwap_flow = ZSCORE(vwap_pressure) * ZSCORE(turnover_surge)
    vwap_component = ZSCORE(aligned_vwap_flow)

    # 4. Trend-Conditioned Turnover Surge
    # Positive volume surges on rising trends are rewarded, while surges on falling trends are penalized
    turnover_surge_raw = TS_MEAN(turnover, 10) / (TS_MEAN(turnover, 63) + 1e-5)
    trend_sign = SIGN(DECAYLINEAR(DELTA(c, 21), 10))
    conditioned_surge = ZSCORE(turnover_surge_raw * trend_sign)

    # 5. Combined Raw Signal
    # Merge the three orthogonal microstructural and trend components
    combined_raw = overnight_component + vwap_component + conditioned_surge

    # 6. Smooth the Combined Signal to Minimize Annualized Portfolio Turnover
    # A long 63-day DECAYLINEAR filter ensures a slow and steady signal that preserves the Martin ratio
    smoothed_signal = DECAYLINEAR(combined_raw, 63)

    # 7. Final Cross-Sectional Ranking
    return RANK(smoothed_signal)