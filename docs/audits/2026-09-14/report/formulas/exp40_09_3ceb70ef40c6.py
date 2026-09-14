from __future__ import annotations
import pandas as pd
from helper import SHIFT, ZSCORE, REGBETA, EMA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack data for alpha calculation
    # Using adj_close for returns and mkt_ret for market neutrality
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # 1. Market-Neutral Residual Momentum
    # Estimate beta over 20 bars (reduced from 50) to adapt to hourly regime shifts faster.
    beta = REGBETA(ret, mkt, 20)
    resid_ret = ret - beta.shift(1) * mkt
    
    # Capture trend persistence using EMA instead of cumulative sum.
    # EMA(20) provides a smoother trend capture than a fixed-window sum.
    mom = EMA(resid_ret, 20)

    # 2. Robust Liquidity-Adjusted Volatility Scaling
    # Instead of raw division (h-l)/v which is prone to outliers,
    # we use the ratio of ranks to ensure stationarity and robustness.
    vol_scale = RANK(h - l) / RANK(v + 1e-9)

    # 3. Combine momentum and volatility scaling
    raw = mom * vol_scale

    # 4. Agility-Focused Smoothing
    # Reducing EMA span to 20 improves responsiveness to new information
    # and reduces the excessive signal persistence (autocorrelation).
    factor = EMA(raw, 20)

    # 5. Cross-sectional normalization
    # ZSCORE stabilizes the signal distribution at each bar.
    return ZSCORE(factor)