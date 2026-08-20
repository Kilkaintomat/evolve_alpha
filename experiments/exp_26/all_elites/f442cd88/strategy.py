from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, LOG, TS_SUM

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    close_lag = close.shift(1)
    volume = panel['volume'].unstack('secid')
    
    # 1. Volume-conviction filtered Overnight Gap
    # Normalize gap by relative liquidity to identify high-conviction overnight moves
    avg_vol = TS_SUM(volume, 60) / 60
    rel_vol = volume / (avg_vol + 1e-9)
    overnight_gap = LOG(open_px / close_lag.replace(0, np.nan))
    
    # Use 10-day EMA to balance responsiveness and signal turnover
    gap_signal = EMA(overnight_gap * rel_vol, 10)
    
    # 2. Intraday Reversal component
    # Subtract intraday drift to isolate the gap's predictive component of overnight sentiment
    intraday_ret = LOG(close / open_px)
    raw_signal = gap_signal - EMA(intraday_ret, 10)
    
    # 3. Final Ranking
    # Use RANK instead of ZSCORE to avoid outlier sensitivity and stabilize portfolio weights
    return RANK(raw_signal)