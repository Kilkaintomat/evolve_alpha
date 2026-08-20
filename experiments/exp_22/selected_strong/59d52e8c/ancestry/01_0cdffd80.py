from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MAX, TS_MIN, TS_CORR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    
    # Calculate abnormal volume: current volume relative to 60-day trend
    # This captures sudden institutional flow shocks rather than absolute scale
    v_ema = EMA(v, 60)
    abnormal_v = v / v_ema.replace(0.0, np.nan)
    
    # Calculate 12-day price channel normalization to bound inputs
    rng = (TS_MAX(h, 12) - TS_MIN(lo, 12)).replace(0.0, np.nan)
    pos = (c - TS_MIN(lo, 12)) / rng
    
    # Calculate raw signal: negative correlation between price-channel position and liquidity shock
    # 6-day window to remain responsive to short-term microstructure shifts
    raw_signal = -1.0 * TS_CORR(RANK(pos), RANK(abnormal_v), 6)
    
    # Apply EMA decay to the resulting cross-sectional ranks
    # This smooths the signal, reducing style_max_corr and minimizing turnover penalties
    # EMA is used to give more weight to recent days while preserving history
    final_factor = EMA(raw_signal, 20)
    
    return final_factor