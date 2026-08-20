from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, REGBETA, DECAYLINEAR, SIGNEDPOWER, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs to wide format for cross-sectional processing
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Decomposition: Overnight gap and Intraday momentum
    overnight_gap = (o - prev_c) / (prev_c + 1e-9)
    intraday_ret = (c - o) / (o + 1e-9)
    
    # 2. Beta-neutral residual return (60-day window)
    beta = REGBETA(ret, mkt_ret, 60)
    alpha_ret = ret - beta.shift(1) * mkt_ret
    
    # 3. Microstructure signals
    exec_pressure = (c - vwap) / (c + 1e-9)
    impact_bias = (val / (vol + 1e-9)) / (c + 1e-9)
    
    # Non-linear combination using SIGNEDPOWER to emphasize high-conviction moves
    raw_signal = (SIGNEDPOWER(ZSCORE(exec_pressure), 1.5) + 
                  SIGNEDPOWER(ZSCORE(alpha_ret), 1.5) + 
                  SIGNEDPOWER(ZSCORE(overnight_gap), 1.5) - 
                  SIGNEDPOWER(ZSCORE(impact_bias), 1.5))
    
    # 4. Regime-adaptive scaling factor based on USDRUB trend to improve Martin recency
    # This dampens signals during macro-volatile periods (regime-adaptive filter)
    fx_trend = TS_MEAN(usdrub.pct_change(10), 20)
    regime_mask = 1.0 / (1.0 + abs(fx_trend))
    
    # 5. Parkinson range volatility (20-day window)
    parkinson_vol = (np.log(h / (lo + 1e-9))**2).rolling(20).mean()
    
    # Apply scaling, smoothing, and regime adjustment
    # DECAYLINEAR(75) stabilizes churn and balances turnover regularizer penalty
    adaptive = (raw_signal * regime_mask) / (parkinson_vol + 1e-9)
    smoothed = DECAYLINEAR(adaptive, 75)
    
    # Final cross-sectional rank for long-only eligibility
    return RANK(smoothed)