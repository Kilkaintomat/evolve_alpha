from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, TS_MAX, TS_MIN, ZSCORE, REGBETA, RANK, EMA, LOG, SIGNEDPOWER, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data into wide format for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Use longer EMA spans to reduce noise sensitivity and improve signal persistence
    c_s = EMA(c, 12)
    h_s = EMA(h, 12)
    l_s = EMA(l, 12)
    v_s = EMA(v, 60)

    # Multi-window oscillators with extended horizons to capture longer-term trends
    mean_rev = (c_s - TS_MEAN(c_s, 60)) / (TS_STD(c_s, 60) + 1e-12)
    stoch = (c_s - TS_MIN(l_s, 120)) / (TS_MAX(h_s, 120) - TS_MIN(l_s, 120) + 1e-12)

    # Volume-weighted signal with dampened log-scaling for robust conviction measurement
    rel_vol = LOG(v_s / (TS_MEAN(v_s, 240) + 1e-12) + 1.0)
    
    # Rolling volatility correlation as a regime-switching indicator
    vol_corr = CORR(TS_STD(ret, 20), mkt, 60)

    # Combined signal using balanced ZSCORE to normalize contributions
    raw_combined = ZSCORE(mean_rev) + ZSCORE(stoch * rel_vol) + ZSCORE(vol_corr)

    # Beta neutralization using a 250-bar regime-stable window
    beta = REGBETA(ret, mkt, 250)
    resid = raw_combined - beta.shift(1) * mkt

    # Final signal output using RANK for stable cross-sectional positioning
    # Exponent reduced to 1.1 to avoid excessive tail-loading observed in previous versions
    final_factor = SIGNEDPOWER(ZSCORE(resid), 1.1)
    return RANK(final_factor)