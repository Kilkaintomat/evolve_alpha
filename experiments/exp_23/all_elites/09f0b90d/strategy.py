from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, EMA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Overnight vs Intraday Decomposition
    # Captured to distinguish overnight risk from intraday liquidity flow
    ovn = (open_p / close.shift(1) - 1.0)
    intraday = (close / open_p - 1.0)
    gap_signal = RANK(ovn - intraday)

    # 2. Amihud Microstructure Proxy
    # Used to identify liquidity-constrained names which often exhibit different return distributions
    amihud = (ret.abs() / (val + 1e-6))
    amihud_rank = RANK(amihud.rolling(20).mean())

    # 3. Cross-sectional Lead-Lag
    # Capture diffusion of market information across the cross-section
    # Uses correlation between stock return and lagged market return
    lagged_beta = TS_CORR(ret, mkt.shift(1), 20)
    lead_lag = RANK(lagged_beta)

    # 4. Volatility Normalization using Parkinson Range
    # RANK-based penalty to prevent extreme volatility from distorting signal tails
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_penalty = RANK(parkinson.rolling(60).mean())

    # 5. Composite Alpha Construction
    # Combining lead-lag dynamics with microstructure and overnight-intraday gaps
    # Weights reflect expected information hierarchy
    raw_signal = (0.4 * lead_lag) + (0.3 * gap_signal) - (0.3 * amihud_rank)

    # 6. Apply penalty and smooth to reduce turnover (target <100x)
    # EMA smoothing provides a decay that helps stabilize the signal over time
    final_signal = raw_signal * (1.0 - 0.2 * vol_penalty)
    return RANK(EMA(final_signal, 20))