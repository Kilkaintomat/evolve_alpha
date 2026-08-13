from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking required data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    adj_c = panel['adj_close'].unstack('secid')

    # 1. Beta-Residual Return: Isolate idiosyncratic component. Using 250-day window for stable beta estimate.
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Parkinson Volatility: Measure structural daily noise. High range often precedes drift reversal.
    parkinson = np.log(h / l + 1e-6)
    
    # 3. Structural Momentum Signal: 60-day trend of residual returns normalized by Parkinson vol.
    # This hybrid captures the 'quality' of the momentum, favoring low-volatility trends.
    trend = EMA(res_ret, 60) / (EMA(parkinson, 20) + 1e-9)

    # 4. Composite Alpha: Rank-based construction ensures cross-sectional robustness.
    # Combining trend persistence with a contrarian range-volatility component.
    raw_signal = RANK(trend) - RANK(parkinson)

    # 5. Temporal Smoothing: Apply 40-day EMA to reduce churn (turnover_reg).
    # This moves the factor into the 'slow/stable' category to avoid transaction cost penalties.
    final_factor = EMA(raw_signal, 40)

    return final_factor