from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary primitives for signal construction
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Structural Component: 252-day residual momentum
    # Isolates idiosyncratic price drift from market-wide trends
    beta = REGBETA(ret, mkt, 250)
    resid = ret - (beta.shift(1) * mkt)
    mom = resid.rolling(252).sum()

    # 2. Microstructure Component: 10-day price pressure normalized by Parkinson volatility
    # Captures short-term price discovery pressure robust to volatility-denominated outliers
    parkinson = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
    vol_adj = parkinson.rolling(10).mean().pow(0.5) + 1e-6
    price_pressure = (ret / vol_adj).rolling(10).sum()

    # 3. Composite Signal: Rank-sum of structural and microstructure components
    # Summing ranks prevents one feature from dominating and ensures a uniform signal distribution
    raw_signal = RANK(mom) + RANK(price_pressure)

    # 4. Temporal Smoothing: Apply 60-day DECAYLINEAR to enforce persistence
    # Reduces high-frequency signal churn and lowers turnover-related costs
    smoothed = DECAYLINEAR(raw_signal, 60)

    # Final cross-sectional ranking ensures stable inputs for the B2 projection engine
    return RANK(smoothed)