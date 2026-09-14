from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, TS_MAX, TS_MIN, ZSCORE, REGBETA, RANK, EMA, LOG, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for vectorized cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Smooth inputs to reduce intraday noise sensitivity
    c_s = EMA(c, 5)
    
    # Stochastic channel (50 bars) captures trend positioning, volume ratio (50 bars) adds conviction
    stoch = (c_s - TS_MIN(l, 50)) / (TS_MAX(h, 50) - TS_MIN(l, 50) + 1e-12)
    vol_ratio = LOG(v / (TS_MEAN(v, 50) + 1e-12) + 1.0)

    # Non-linear combination: using SIGNEDPOWER to enhance signal dispersion in tails
    raw_combined = SIGNEDPOWER(RANK(stoch), 1.5) * SIGNEDPOWER(RANK(vol_ratio), 1.5)

    # Neutralize beta using a 50-bar window for stable idiosyncratic residual estimation
    beta = REGBETA(ret, mkt, 50)
    resid = raw_combined - beta.shift(1) * mkt

    # Final ZSCORE ensures stable cross-sectional positioning for the portfolio manager
    return ZSCORE(resid)