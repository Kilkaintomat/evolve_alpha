from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, TS_MAX, TS_MIN, ZSCORE, REGBETA, RANK, EMA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Apply EMA smoothing to reduce high-frequency noise
    c_s = EMA(c, 5)
    
    # Stochastic oscillator for momentum capture
    stoch = (c_s - TS_MIN(l, 50)) / (TS_MAX(h, 50) - TS_MIN(l, 50) + 1e-12)
    # Relative volume to gauge conviction
    rel_vol = v / (TS_MEAN(v, 60) + 1e-12)

    # Combined signal using multiplicative coupling for trend conviction
    combined_raw = stoch * rel_vol
    
    # Apply volatility scaling to reduce MDD impact during high-vol regimes
    vol_scaler = 1.0 / (TS_STD(ret, 60) + 1e-12)
    scaled_raw = combined_raw * vol_scaler

    # Beta neutralization for idiosyncratic alpha isolation
    beta = REGBETA(scaled_raw, mkt, 40)
    resid = scaled_raw - beta.shift(1) * mkt

    # Use reduced non-linear scaling to emphasize strong signals without over-leveraging outliers
    final_factor = SIGNEDPOWER(RANK(resid), 1.2)

    # Final cross-sectional ranking for stability
    return RANK(final_factor)