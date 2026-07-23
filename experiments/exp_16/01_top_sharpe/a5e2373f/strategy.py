from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns for cross-sectional operations.
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Residualize returns using 63-bar beta to isolate idiosyncratic performance.
    # This ensures the factor is beta-neutral and focuses on firm-specific alpha.
    beta = REGBETA(ret, mkt_ret, 63)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Calculate liquidity intensity: relative volume surge compared to 63-day trend.
    # Using a ratio allows the signal to capture abnormal interest in assets.
    v_ema = EMA(vol, 63)
    liquidity_surge = vol / (v_ema + 1e-12)
    
    # 3. Calculate rolling volatility of residual returns to normalize the signal.
    # This penalizes high-volatility, erratic assets and scales by trend conviction.
    rolling_vol = TS_STD(resid_ret, 63)
    
    # 4. Define raw factor as intensity * return / risk.
    # This non-linear intensity metric improves robustness over simple correlation.
    factor = (resid_ret * liquidity_surge) / (rolling_vol + 1e-12)
    
    # 5. Smooth with 45-bar EMA to balance responsiveness and turnover constraints.
    # This window choice improves recency-weighted IR without exceeding turnover budgets.
    smooth_factor = EMA(factor, 45)
    
    # Returning the wide factor matrix for cross-sectional ranking.
    return smooth_factor