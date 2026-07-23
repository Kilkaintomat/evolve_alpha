from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, RANK, EMA, DECAYLINEAR, TS_CORR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    close = panel['adj_close'].unstack('secid')

    # 1. Isolate idiosyncratic alpha via 126-day beta-neutralization
    # Ensuring signal is beta-neutral reduces sensitivity to major IMOEX sweeps
    beta = REGBETA(ret, mkt_ret, 126)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. Volume-price confirmation: 63-day correlation
    # Identifies regimes where price moves are validated by institutional volume flow
    vp_corr = TS_CORR(ret, vol, 63)

    # 3. Volatility normalization: inverse 63-day std of residual returns
    # Penalizes high-volatility, noisy names; rewards consistent, stable compounding
    inv_vol = 1.0 / (TS_STD(resid_ret, 63) + 1e-12)

    # 4. Composite signal construction
    # Combining residualized trend with volume confirmation and risk-scaling
    # The decay-linear smoother ensures slow, smooth adaptation to trends
    raw_signal = resid_ret * vp_corr * inv_vol
    
    # 5. Decay-linear smoothing to enforce a persistent, slow ranking profile
    # This reduces signal churn (turnover) to meet the <10x target constraint
    smoothed_signal = DECAYLINEAR(raw_signal, 126)

    # 6. Final cross-sectional rank normalization
    # Stabilizes the book construction by ensuring uniform signal distribution
    return RANK(smoothed_signal)