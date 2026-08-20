from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_STD, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primitive wide panels for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    
    # 1. Multi-horizon momentum (60 and 120 days) for structural trend persistence
    # Normalization by price provides stationarity
    mom_60 = (close - close.shift(60)) / close.shift(60).replace(0, np.nan)
    mom_120 = (close - close.shift(120)) / close.shift(120).replace(0, np.nan)
    trend_signal = (RANK(mom_60) + RANK(mom_120)) / 2.0
    
    # 2. Microstructure decomposition: Overnight gap vs Intraday move
    # Captures frictions in opening and closing auction processes
    overnight_gap = (open_p - prev_close) / prev_close
    intraday_ret = (close - open_p) / open_p
    micro_signal = RANK(overnight_gap - intraday_ret)
    
    # 3. Volatility dampener: 60-day return standard deviation
    # Reduces sensitivity to outliers in high-volatility regimes
    vol = TS_STD((close / prev_close) - 1.0, 60)
    vol_adj = 1.0 / (vol + 1e-6)
    
    # 4. Composite Alpha: Interaction between trend, gap-micro, and vol-adjustment
    # Interaction improves differentiation from pure momentum/reversal styles
    combined = trend_signal * micro_signal * RANK(vol_adj)
    
    # 5. Decay smoothing: Applying linear decay to force signal persistence
    # Significantly lowers turnover and keeps it within the regularizer-friendly zone
    return RANK(DECAYLINEAR(combined, 60))