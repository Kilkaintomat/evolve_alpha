from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    prev_c = c.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Normalized daily returns (intraday and overnight gaps)
    # Normalizing by Parkinson Range to focus on volatility-adjusted price pressure
    intraday_ret = (c / o) - 1
    overnight_ret = (o / prev_c) - 1
    parkinson_vol = (np.log(h / l + 1e-9)**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(60).mean().pow(0.5) + 1e-6
    
    # Combine components with volatility-adjusted intraday/overnight pressure
    raw_signal = (intraday_ret + overnight_ret) / vol_adj

    # 2. Beta Residualization: Ensure neutrality for B2 book
    # Use REGBETA (250-bar) to isolate idiosyncratic return components
    beta = REGBETA(ret, mkt, 250)
    residual_return = ret - beta.shift(1) * mkt

    # 3. Composite Signal Construction: Merge microstructure pressure with residual momentum
    # Signal is conditioned on idiosyncratic returns to filter out market noise
    composite = raw_signal + residual_return

    # 4. Temporal smoothing (20-day DECAYLINEAR) to improve stability and reduce turnover churn
    smoothed = DECAYLINEAR(composite, 20)

    # 5. Final cross-sectional ranking and ZSCORE for robustness in subspace projection
    # ZSCORE ensures that extreme outliers do not dominate the beta-neutral book construction
    return ZSCORE(RANK(smoothed))