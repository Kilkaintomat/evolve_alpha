from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, RANK, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core pricing, volume, and market data for alpha calculation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Idiosyncratic residual momentum: 30-day window for improved responsiveness
    # 252-day beta window remains stable for risk adjustment
    beta = REGBETA(ret, mkt, 252)
    resid_ret = ret - beta.shift(1) * mkt
    momentum = resid_ret.rolling(30).mean()
    
    # 2. Overnight gap signal component: (Open/Close_prev) - 1
    # Captures non-continuous jump risk to differentiate from pure daily momentum
    gap = (o / c.shift(1)) - 1
    
    # 3. Volatility proxy: Parkinson range (log(h/l)^2) for better regime sensitivity
    # This non-linear volatility measure helps dampen exposure during stress periods
    parkinson = (np.log(h / l)**2).rolling(20).mean()
    
    # 4. Hybridize momentum and gap, scaled by inverse volatility
    # Combining these mechanisms reduces reliance on a single anomaly
    # Added small epsilon for numerical stability
    combined_signal = (momentum + gap) / (parkinson + 1e-9)
    
    # 5. Apply 20-day DECAYLINEAR to smooth the factor path and reduce churn
    # Faster decay (20 vs 40) ensures the factor responds to shifts quicker
    smoothed_signal = DECAYLINEAR(combined_signal, 20)

    # Final cross-sectional ranking to standardize for long-only book
    return RANK(smoothed_signal)