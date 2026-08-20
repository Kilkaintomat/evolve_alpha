from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, ZSCORE, EMA, REGBETA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Residualized Return calculation for beta-neutrality
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Institutional Flow Proxy: Multi-window residual correlation to capture institutional trends
    flow_short = CORR(resid_ret, val, 15)
    flow_long = CORR(resid_ret, val, 60)
    flow = flow_short + 0.5 * flow_long
    
    # 3. Microstructure: Gap vs Drift decomposition
    overnight_gap = (open_p / prev_close) - 1
    intraday_drift = (close / open_p) - 1
    noise_decomp = overnight_gap + intraday_drift
    
    # 4. Noise Filter: Parkinson Range Volatility (10-day) normalized as log dispersion
    parkinson_vol = np.sqrt(np.log(high/low)**2 / (4 * np.log(2)))
    noise_filter = 1.0 / (parkinson_vol.rolling(10).mean() + 1e-9)
    
    # 5. Composite Alpha Mechanism: Interaction of flow, microstructure, and volatility
    # Using SIGNEDPOWER to emphasize signal extremes before ranking
    raw_signal = SIGNEDPOWER(flow * noise_decomp * noise_filter, 2.0)
    
    # 6. Temporal Smoothing: 60-bar EMA for improved stability and lower turnover regularizer penalty
    # Increasing window from 12 to 60 significantly reduces churn
    smoothed = EMA(raw_signal, 60)
    
    # 7. Final Cross-Sectional Ranking
    # Final output is ZSCORE-normalized for stability in beta-neutral projection
    return RANK(ZSCORE(smoothed))