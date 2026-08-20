from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking required data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Beta-Residual Return: Isolate idiosyncratic component.
    # Using 250-day window for stable beta estimate as per lineage guidance.
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Parkinson Volatility: Measure structural daily noise.
    # High range often precedes drift reversal; useful as a contrarian indicator.
    parkinson = np.log((h / l).clip(lower=1.0) + 1e-6)
    
    # 3. Structural Momentum Signal: 60-bar DECAYLINEAR trend of residual returns.
    # Prioritizes recent residuals to improve signal timeliness without shortening the total horizon.
    trend = DECAYLINEAR(res_ret, 60) / (EMA(parkinson, 20) + 1e-9)

    # 4. Composite Alpha: Rank-based construction ensures cross-sectional robustness.
    # Combining trend persistence with a contrarian range-volatility component.
    raw_signal = RANK(trend) - RANK(parkinson)

    # 5. Temporal Smoothing: Apply 40-day EMA to reduce churn.
    # Keeps signal turnover low (<20) to satisfy the turnover regularizer constraint.
    final_factor = EMA(raw_signal, 40)

    return final_factor