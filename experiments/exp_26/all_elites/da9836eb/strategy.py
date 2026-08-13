from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional processing
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # 1. Lead-Lag mechanism: idiosyncratic response to lagged market return
    # Capture sensitivity to market moves without direct beta exposure
    beta = REGBETA(ret, mkt_ret, 60)
    # Compute idiosyncratic drift relative to market
    alpha_drift = ret - beta.shift(1) * mkt_ret
    # Lead-lag interaction signal with lagged market moves
    raw_signal = alpha_drift * mkt_ret.shift(1)
    
    # 2. Volatility Scaling and Macro-Filter
    # Parkinson vol dampens signals in noisy regimes to prioritize stable price discovery
    parkinson_vol = (high / (low + 1e-9)).apply(np.log).pow(2).rolling(60).mean().pow(0.5)
    # Smoothed FX trend for macro-regime interaction
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    
    # Combine drift signal with volatility dampener and macro bias
    # Use sign of FX trend to avoid excessive regime-switch churn
    macro_scaled = (raw_signal / (parkinson_vol + 1e-9)) * np.sign(fx_trend.rolling(20).mean())
    
    # 3. Robust normalization and Smoothing
    # RANK suppresses outliers and DECAYLINEAR(90) reduces turnover cost
    ranked_signal = RANK(macro_scaled)
    smooth_signal = DECAYLINEAR(ranked_signal, 90)
    
    # Final return of rank to maintain cross-sectional consistency
    return RANK(smooth_signal)