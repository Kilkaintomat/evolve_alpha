from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs for cross-sectional alignment
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')

    # 1. Residual Performance: Capture idiosyncratic alpha via 20-day beta-neutralization
    beta = REGBETA(ret, mkt, 20)
    res_ret = ret - beta.shift(1) * mkt

    # 2. Liquidity proxy: Scale-invariant inverse turnover to flag illiquid anomalies
    liq_proxy = 1.0 / (turnover.rolling(20).median() + 1e-6)

    # 3. Macro conditioning: 20-day USDRUB trend to provide orthogonal tilt
    usd_trend = (usd - usd.shift(20)) / (usd.shift(20) + 1e-9)

    # 4. Volatility capping: Inverse 252-day Parkinson volatility to penalize high-vol junk
    parkinson = (np.log(h / (l + 1e-9))**2).rolling(252, min_periods=50).mean()
    vol_cap = 1.0 / (np.sqrt(parkinson) + 1e-6)

    # 5. Signal Synthesis: Interaction of residual returns, liquidity, and macro trend
    # Multiplicative interaction suppresses noise in illiquid and high-vol regimes
    raw_signal = ZSCORE(res_ret) * liq_proxy * SIGN(usd_trend) * ZSCORE(vol_cap)

    # 6. Smoothing: 8-bar EMA for balanced responsiveness to recent regime changes
    # Applying DECAYLINEAR for recency-focused alpha synthesis
    decayed = DECAYLINEAR(raw_signal, 10)
    smoothed = EMA(decayed, 8)

    # Return final rank for cross-sectional ordering
    return RANK(smoothed)