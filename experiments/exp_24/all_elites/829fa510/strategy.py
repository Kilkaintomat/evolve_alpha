from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, TS_MEAN, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and volume data
    c = panel['adj_close'].unstack('secid')
    prev_c = c.shift(1)
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: Improved volatility-adjusted spread proxy (Parkinson)
    # Captures liquidity frictions more robustly than simple H/L ratios.
    range_vol = (np.log(h / (l + 1e-9))**2).rolling(20).mean()
    spread_proxy = (h - l) / (c + 1e-9) / (range_vol + 1e-9)

    # 2. Overnight vs Intraday decomposition
    # Captures alpha from gap behavior; weighted by return sign.
    gap_ret = (prev_c / (o + 1e-9)) - 1.0
    gap_signal = gap_ret * np.sign(ret)

    # 3. Combine microstructure and gap components
    raw_alpha = -0.5 * ZSCORE(spread_proxy) + 0.5 * ZSCORE(gap_signal)

    # 4. Market Neutralization
    # Explicitly remove market-beta to improve the beta-neutral book (B2) performance.
    beta = REGBETA(raw_alpha, mkt_ret, 60)
    res_alpha = raw_alpha - beta.shift(1) * mkt_ret

    # 5. Smoothing and Ranking
    # Reduce turnover while maintaining responsiveness to microstructure shifts.
    smoothed = DECAYLINEAR(res_alpha, 15)
    
    return RANK(smoothed)