from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Use adjusted close for returns to handle dividends and splits correctly
    adj_c = panel["adj_close"].unstack("secid")
    ret = DELTA(adj_c, 1) / SHIFT(adj_c, 1)
    
    # 1. Risk-adjusted Momentum (3-day window, 30 bars)
    # Shorter window than Parent 2 to capture fresher trends per [lookback_tuning]
    ret_30 = adj_c / SHIFT(adj_c, 30) - 1.0
    vol_30 = TS_STD(ret, 30)
    mom_signal = RANK(ret_30 / (vol_30 + 1e-6))
    
    # 2. Structural Conviction (Closing Strength)
    # [structural_conviction] insight: use TS_RANK to capture relative strength
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    intra_pos = (c - l) / (h - l + 1e-6)
    struct_signal = TS_RANK(intra_pos, 50)
    
    # 3. Price-Volume Dynamics
    # [feature_engineering] insight: use turnover instead of raw volume
    # [window_mismatch] insight: shorten CORR window to 30 bars
    turnover = panel["turnover"].unstack("secid")
    pv_corr = TS_CORR(ret, turnover, 30)
    
    # Combine signals additively using RANK to ensure equal contribution
    # [signal_composition] insight: additive RANK avoids outlier compression
    combined_conviction = mom_signal + RANK(struct_signal) - RANK(pv_corr)
    
    # Cross-sectional normalization to center the signal for B2 projection
    norm_signal = ZSCORE(combined_conviction)
    
    # Final smoothing to manage turnover penalty
    # EMA(60) provides a 6-day memory, balancing responsiveness and churn
    alpha = EMA(norm_signal, 60)
    
    return alpha