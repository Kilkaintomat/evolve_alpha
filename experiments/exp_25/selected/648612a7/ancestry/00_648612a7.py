from __future__ import annotations
import pandas as pd
from helper import IMAX, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and liquidity context
    # Use high price to build recency of extreme levels
    h = panel["high"].unstack("secid")
    # Use turnover as a proxy for liquidity conviction in trend formation
    v = panel["turnover"].unstack("secid")
    # Calculate raw returns for volatility scaling to manage signal risk
    r = panel["ret"].unstack("secid")
    
    # Calculate high-recency signal over a 60-bar window
    # IMAX60 provides the bar index of the maximum, normalized to [0, 1]
    recency = IMAX(h, 60) / 60
    
    # Condition the trend signal with relative turnover
    # Higher volume at high-water marks indicates stronger market consensus
    volume_weight = v / v.rolling(60).mean()
    signal = recency * volume_weight
    
    # Normalize by trailing 20-bar volatility to reduce signal sensitivity 
    # to high-variance assets that contribute to drawdown
    vol_scale = TS_STD(r, 20)
    refined_signal = signal / (vol_scale + 1e-9)
    
    # Apply cross-sectional ZSCORE to stabilize ranking and ensure 
    # liquidity-driven cross-sectional ordering
    return ZSCORE(refined_signal)