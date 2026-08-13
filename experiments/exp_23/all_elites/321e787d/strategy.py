from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, RANK, DECAYLINEAR, TS_MEAN, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional processing
    # Using adj_close for momentum and returns to maintain consistency across splits
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Amihud-inspired liquidity anomaly: proxy for price impact sensitivity
    # Using absolute residual returns divided by trading value as a liquidity measure
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - beta.shift(1) * mkt
    amihud = (resid_ret.abs() / (val + 1e-6)).rolling(30).mean()
    
    # 2. Volume-price divergence: capture divergence between liquidity and returns
    # CORR(volume, ret) acts as a signal for trend exhaustion or institutional accumulation
    vol_log = np.log1p(vol)
    vp_divergence = TS_CORR(vol_log, ret, 40)
    
    # 3. Non-linear interaction: Combine liquidity pressure with volume signals
    # Multiply the liquidity proxy by the divergence signal to capture regime-specific alpha
    # The amihud signal identifies sensitivity, while divergence indicates trend health
    combined_signal = amihud * vp_divergence
    
    # 4. Smoothing to balance responsiveness and turnover
    # 90-day DECAYLINEAR window reduces churn compared to shorter windows,
    # while remaining more adaptable than the previous 150-day window.
    smoothed = DECAYLINEAR(combined_signal, 90)
    
    # 5. Final cross-sectional ranking
    # RANK ensures cross-sectional neutrality for the long-only book
    return RANK(smoothed)