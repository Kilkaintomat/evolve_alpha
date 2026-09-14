from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, TS_MAX, TS_MIN, ZSCORE, REGBETA, RANK, EMA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Use 20-bar EMA to reduce high-frequency intraday noise
    c_s = EMA(c, 20)
    
    # Calculate mean reversion using a 50-bar window to align with IC decay
    mean_rev = (c_s - TS_MEAN(c_s, 50)) / (TS_STD(c_s, 50) + 1e-12)
    stoch = (c_s - TS_MIN(l, 50)) / (TS_MAX(h, 50) - TS_MIN(l, 50) + 1e-12)

    # Use ZSCORE of relative volume to normalize conviction across different assets
    vol_rel = ZSCORE(v / (TS_MEAN(v, 60) + 1e-12))

    # Combine signals and apply volatility penalty to filter out noisy, unstable regimes
    raw_combined = RANK(mean_rev) + RANK(stoch) + vol_rel
    vol_penalty = ZSCORE(TS_STD(ret, 20))
    raw_signal = raw_combined / (1.0 + 0.5 * vol_penalty)

    # Neutralize beta using 50-bar window for balanced regime adaptation
    beta = REGBETA(raw_signal, mkt, 50)
    resid = raw_signal - (beta.shift(1) * mkt)

    # Final cross-sectional ranking to ensure stability and distribution neutrality
    return RANK(resid)