from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, RANK, ZSCORE, DECAYLINEAR, TS_MEAN, TS_CORR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Residualize returns to decouple from market beta and isolate idiosyncratic alpha
    beta = REGBETA(ret, mkt_ret, 63)
    res_ret = ret - (beta.shift(1) * mkt_ret)
    
    # 2. Lagged Lead-Lag Interaction: Capture information diffusion
    # Correlations between return residuals and lagged market returns define price-inefficiency leads
    lead_lag = TS_CORR(res_ret, mkt_ret.shift(1), 20)
    
    # 3. Overnight vs Intraday decomposition with ZSCORE for balanced contribution
    # Standardizing components prevents one alpha logic from drowning out others
    overnight = ZSCORE((o - SHIFT(c, 1)) / SHIFT(c, 1))
    intraday = ZSCORE((c - o) / o)
    
    # 4. Microstructure: Normalized volume-price friction
    # Capture imbalances between trading activity and returns
    micro_friction = ZSCORE(TS_CORR(res_ret, vol, 20))
    
    # 5. Composite signal: Combine lead-lag, return legs, and microstructure friction
    # Weighted sum targets a more diverse alpha narrative than pure momentum
    raw_alpha = (0.4 * lead_lag) + (0.2 * overnight) + (0.2 * intraday) + (0.2 * micro_friction)
    
    # 6. Smoothing: Reduced decay window (30-day) to improve responsiveness
    # Balances signal churn with the need for persistence in the T+1 execution frame
    smoothed = DECAYLINEAR(raw_alpha, 30)
    
    # 7. Final cross-sectional normalization for stability in long-only book
    return RANK(smoothed)