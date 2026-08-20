from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input data for cross-sectional processing
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    tr = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Idiosyncratic return extraction (42-day beta window aligns with signal sensitivity)
    beta = REGBETA(ret, mkt_ret, 42)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Dual-friction liquidity adjustment: use volume and turnover to refine impact
    friction_penalty = v * (tr + 1e-9)
    amihud_score = idiosyncratic_ret / (friction_penalty + 1e-9)

    # 3. Dynamic Parkinson Volatility Dampener
    # Using EMA for volatility to reduce lag compared to rolling mean
    p_vol = (np.log(h / (lo + 1e-9))**2)
    vol_dampener = 1.0 / (np.sqrt(EMA(p_vol, 21)) + EMA(TS_STD(ret, 21), 21) + 1e-9)

    # 4. Structural Trend Signal with 126-day responsiveness 
    # Increased smoothing window to reduce signal turnover (churn)
    weighted_signal = amihud_score * vol_dampener
    smoothed_trend = DECAYLINEAR(weighted_signal, 126)

    # 5. Final cross-sectional ranking
    # RANK ensures relative performance selection across the liquid universe
    return RANK(smoothed_trend)