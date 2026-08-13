from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, REGBETA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c_prev = c.shift(1)
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Overnight vs Intraday Alpha Decomposition
    overnight_ret = (o / c_prev) - 1.0
    intraday_ret = (c / o) - 1.0

    # 2. Lead-lag Beta Asymmetry: 5-day return-market correlation
    # Captures predictive information about beta exposures
    lead_lag = TS_CORR(ret, mkt, 5)

    # 3. Liquidity Scaling: Inverse median turnover dampens impact of illiquidity
    liq_factor = 1.0 / (val.rolling(60).median() + 1e-6)
    
    # 4. Signal Generation: Combined horizons with lead-lag alpha
    raw_signal = (-0.5 * overnight_ret) + (0.5 * intraday_ret) + (0.3 * lead_lag)
    raw_signal = raw_signal * liq_factor

    # 5. Beta-Neutralization for Idiosyncratic Alpha
    beta_val = REGBETA(ret, mkt, 60)
    neutral_signal = raw_signal - (beta_val.shift(1) * mkt)

    # 6. Adaptive Smoothing: Variable decay based on Parkinson Range Volatility
    # Higher volatility creates faster decay to avoid noise; lower vol allows longer trends
    parkinson_vol = ((np.log(h) - np.log(l))**2) / (4 * np.log(2))
    decay = 1.0 / (1.0 + parkinson_vol.rolling(20).mean())
    
    # Apply adaptive smoothing to the signal to manage turnover
    smoothed = neutral_signal * decay
    smoothed = EMA(smoothed, span=60)

    # Final cross-sectional normalization ensures stationary ranking
    return ZSCORE(smoothed)