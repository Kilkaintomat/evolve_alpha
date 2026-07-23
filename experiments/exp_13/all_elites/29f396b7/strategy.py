from __future__ import annotations

import pandas as pd
import numpy as np
from helper import RANK, SIGN, TS_MEAN, TS_STD, EMA, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic inputs from multiindex panel
    close = panel["close"].unstack("secid")
    open_px = panel["open"].unstack("secid")
    high = panel["high"].unstack("secid")
    low = panel["low"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    turnover = panel["turnover"].unstack("secid").fillna(0.0)
    
    # 1. Decompose returns into overnight gap and intraday components
    # This helps isolate institutional liquidity shocks from retail-driven intraday swings
    gap_ret = (open_px / close.shift(1) - 1.0).fillna(0.0)
    intraday_ret = (close / open_px - 1.0).fillna(0.0)
    
    # Combine components: emphasize overnight gap consistency and intraday drift
    combined_flow = (SIGN(gap_ret) * 0.4 + SIGN(intraday_ret) * 0.6) * turnover
    
    # 2. Parkinson-style volatility proxy using high/low range
    # Formula: sqrt( (1 / (4 * ln(2))) * ln(high/low)^2 )
    # We use a 90-day rolling mean of this range variance proxy, then take the square root
    hl_ratio = LOG(high / (low + 1e-8))
    parkinson_variance = (hl_ratio * hl_ratio) / (4.0 * 0.6931471805599453)
    parkinson_vol = (TS_MEAN(parkinson_variance, 90) + 1e-8).apply(np.sqrt)
    
    # 3. Smooth the volume-signed flow over a slow 90-day window
    smooth_flow = TS_MEAN(combined_flow, 90)
    
    # 4. Parkinson risk-adjustment to penalize unstable price paths
    risk_adj_flow = smooth_flow / parkinson_vol
    
    # 5. Apply a slower 30-bar EMA to dramatically lower daily ranking churn and turnover
    slow_factor = EMA(risk_adj_flow, 30)
    
    return RANK(slow_factor)