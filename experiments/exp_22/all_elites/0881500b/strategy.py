from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction: Unstack for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate returns and beta-neutralized residual returns
    ret = adj_c.pct_change(fill_method=None)
    beta = REGBETA(ret, mkt_ret, 60) # Longer beta window for stability
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # 1. Short-term residual momentum (10-day EMA)
    mom_short = EMA(res_ret, 10)
    
    # 2. Long-term trend (252-day return) to anchor factor stability
    mom_long = (adj_c / adj_c.shift(252)) - 1.0
    
    # 3. Volume-Price Trend (VPT) proxy as volume-weighted momentum
    # Captures institutional conviction via high-volume price advances
    vpt = (v * (adj_c.pct_change()))
    vpt_signal = EMA(vpt, 20)
    
    # 4. Overnight Gap component to capture idiosyncratic sentiment
    gap = (o / c.shift(1)) - 1.0
    
    # 5. Volatility dampening using Parkinson range (High/Low)
    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_damp = EMA(parkinson, 40).replace(0.0, np.nan) ** 0.5
    
    # 6. Composite construction: combine momentum, trend, and volume signals
    # RANK ensures cross-sectional robustness; vol_damp normalization keeps tails sane
    raw_signal = (RANK(mom_short) + RANK(mom_long) + RANK(vpt_signal) + RANK(gap)) / (vol_damp + 1e-9)
    
    # 7. Final smoothing: 60-day DECAYLINEAR to minimize churn and optimize turnover_reg
    # This addresses the high signal_turnover_ann penalty
    return DECAYLINEAR(raw_signal, 60)