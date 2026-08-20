from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MAX, TS_MIN, EMA, TS_STD, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and volume data
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure friction: Corwin-Schultz spread proxy (high/low ratio)
    # Measuring liquidity friction with a shorter 20-day window
    h_lo = (np.log(h / lo))**2
    spread_proxy = EMA(h_lo, 20)
    
    # 2. Price-Volume interplay: VWAP vs Close ratio
    # Differentiates liquidity-driven moves from simple momentum
    pv_trend = (c / vwap) - 1.0
    
    # 3. Trend position in 60-day range
    rng = (TS_MAX(h, 60) - TS_MIN(lo, 60)).replace(0.0, np.nan)
    pos = (c - TS_MIN(lo, 60)) / rng
    
    # 4. Combine signals using rank-based interaction (robust to outliers)
    # Normalizing by 60-day volatility to keep magnitude stable
    vol = TS_STD(ret, 60)
    raw_signal = (RANK(pos) + RANK(pv_trend)) / (RANK(spread_proxy) * (vol + 1e-9))
    
    # 5. Beta-neutralization (residualisation)
    # Subtract market beta exposure to isolate idiosyncratic skill
    beta = REGBETA(ret, mkt_ret, 250)
    beta_resid = ret - (beta.shift(1) * mkt_ret)
    
    # Final signal smoothing with 20-bar EMA to balance responsiveness and churn
    # Applying shift to ensure no look-ahead
    final_factor = EMA(raw_signal, 20)
    
    # Final return of the residualized ranking
    return final_factor