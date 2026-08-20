from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, SCALE, DECAYLINEAR, REGBETA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Estimate responsive beta using a 63-bar window to adapt to regime shifts
    beta = REGBETA(ret, mkt_ret, 63)
    residual_ret = ret - (beta.shift(1) * mkt_ret)
    
    # 2. Calculate volume-price correlation to identify microstructure frictions
    # We use a 20-day window to capture short-term imbalances
    micro_friction = TS_CORR(residual_ret, vol, 20)
    
    # 3. Adjust by relative turnover to ensure signal quality is liquidity-aware
    # This prevents high-volume, low-activity stocks from dominating the correlation signal
    liquidity_adjusted = micro_friction * RANK(turnover)
    
    # 4. Smoothing via DECAYLINEAR (40-day) to reduce signal churn/turnover regularizer
    # 40-day provides a balance between responsiveness and the decay horizon gate
    smoothed = DECAYLINEAR(liquidity_adjusted, 40)
    
    # 5. Cross-sectional scaling to normalize signal impact for long-only book
    return SCALE(smoothed)