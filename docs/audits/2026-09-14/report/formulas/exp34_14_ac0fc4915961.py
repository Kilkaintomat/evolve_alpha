from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, TS_MAX, TS_MIN, ZSCORE, REGBETA, RANK, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for vectorized cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Reduced EMA span to 12 to improve signal reactivity on hourly bars
    c_s = EMA(c, 12)
    h_s = EMA(h, 12)
    l_s = EMA(l, 12)

    # Shorter windows (20/40) to capture mean reversion and regime-shifting trends faster
    mean_rev = (c_s - TS_MEAN(c_s, 20)) / (TS_STD(c_s, 20) + 1e-12)
    stoch = (c_s - TS_MIN(l_s, 40)) / (TS_MAX(h_s, 40) - TS_MIN(l_s, 40) + 1e-12)

    # Volume normalization to filter noise-driven volatility
    v_norm = v / (TS_MEAN(v, 60) + 1e-12)
    
    # Rank-based integration to ensure robustness against cross-sectional outliers
    vol_signal = RANK(stoch * v_norm)
    raw_combined = RANK(mean_rev) + vol_signal

    # Beta neutralization using a shorter 25-bar window for dynamic market sensitivity
    beta = REGBETA(ret, mkt, 25)
    resid = raw_combined - (beta.shift(1) * mkt)

    # Use ZSCORE for cross-sectional scaling to preserve signal variance
    return ZSCORE(resid)