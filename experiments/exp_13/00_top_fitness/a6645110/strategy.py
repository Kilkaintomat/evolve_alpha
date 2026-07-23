from __future__ import annotations

import pandas as pd
from helper import RANK, SIGN, TS_MEAN, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic inputs from multiindex panel
    ret = panel["ret"].unstack("secid")             # Raw daily returns
    turnover = panel["turnover"].unstack("secid")   # Daily turnover (volume / shares outstanding)
    
    # 1. Compute Sign-Only Momentum scaled by liquidity (turnover ratio)
    # This gives high weight to days where consistent direction matches active interest
    signed_turnover = SIGN(ret) * turnover.fillna(0.0)
    
    # 2. Smooth the volume-signed momentum over a slow 90-day window
    # Slower smoothing reduces annual turnover and ranking churn
    smooth_flow = TS_MEAN(signed_turnover, 90)
    
    # 3. Path quality conditioning: divide by trailing volatility of returns
    # This penalizes high-drawdown, choppy stocks, emphasizing smooth grind
    volatility = TS_STD(ret, 90)
    
    # Avoid division by zero by stabilizing the denominator
    risk_adj_flow = smooth_flow / (volatility + 1e-6)
    
    # 4. Apply a slow EMA to the final normalized scores to minimize daily ranking churn
    slow_factor = EMA(risk_adj_flow, 10)
    
    return RANK(slow_factor)