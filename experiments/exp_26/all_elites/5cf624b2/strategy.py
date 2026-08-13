from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Microstructure Alpha: Intraday gap and drift dynamics
    # Intraday drift captures momentum/reversal, overnight gap captures sentiment
    drift = (c / o) - 1.0
    gap = (o / c_prev) - 1.0
    # Volume-weighted intensity captures institutional conviction
    conviction = (ret * v).rolling(20).mean() / (v.rolling(20).mean() + 1e-9)
    micro_signal = (drift + gap) * conviction

    # 2. Beta-Neutralization for residual skill capture
    # Use 60d rolling window for beta to balance stability and adaptation
    beta = REGBETA(ret, mkt, 60)
    resid_alpha = micro_signal - (beta.shift(1) * mkt)

    # 3. Volatility Scaling with smoothed Parkinson range
    # Reduces sensitivity to temporary volatility spikes using EMA smoothing
    parkinson_vol = ((np.log(h) - np.log(l))**2).rolling(60).mean().pow(0.5)
    scaled_alpha = resid_alpha / (EMA(parkinson_vol, span=20) + 1e-9)

    # 4. Final smoothing to manage turnover costs
    # EMA(20) provides a balance between information decay and churn
    final_signal = EMA(scaled_alpha, span=20)

    # Return RANK to maintain cross-sectional consistency for book projection
    return RANK(final_signal)