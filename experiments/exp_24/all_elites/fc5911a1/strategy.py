from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, CORR, REGBETA, TS_CORR, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core features
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    p_c = c.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    
    # 1. Idiosyncratic Residual Return (60-day window for stable beta)
    beta = REGBETA(ret, mkt, 60)
    res_ret = ret - beta.shift(1) * mkt
    
    # 2. Macro-Tilt: Brent trend-adjusted sensitivity
    # Sign-flip allows signal to stay relevant during regime reversals
    brent_trend = brent / brent.shift(20) - 1.0
    macro_tilt = TS_CORR(ret, brent.pct_change(1), 20) * SIGN(brent_trend)

    # 3. Overnight Gap Alpha with Volatility Mask
    # Focuses on behavioral reactions following overnight news
    gap = (o / p_c) - 1.0
    vol_mask = (ret.rolling(20).std() > ret.rolling(120).std()).astype(float)
    gap_signal = gap * vol_mask

    # 4. Adaptive Liquidity Penalty (Amihud)
    # Median-based roll to avoid outlier distortion in thin names
    amihud = (ret.abs() / (val + 1e-9)).rolling(20).median()

    # 5. Rank-Based Blending assembly
    # Rank-blending dampens outlier variance and improves robustness
    alpha = RANK(res_ret) + 0.5 * RANK(macro_tilt) + 0.5 * RANK(gap_signal) - RANK(amihud)
    
    # Standardize output for consistency
    return RANK(alpha)