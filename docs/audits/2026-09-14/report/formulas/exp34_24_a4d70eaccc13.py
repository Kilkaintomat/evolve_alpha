from __future__ import annotations
import pandas as pd
from helper import TS_MAX, TS_MIN, RANK, TS_MEAN, REGBETA, SIGNEDPOWER, DELTA, EMA, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack raw data for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 20-bar stochastic oscillator captures short-term price cycle exhaustion
    stoch = RANK((c - TS_MIN(lo, 20)) / (TS_MAX(h, 20) - TS_MIN(lo, 20) + 1e-12))
    
    # Volume conviction filter: relative turnover normalized to 40 bars
    v_conv = RANK(v / (TS_MEAN(v, 40) + 1e-12))
    
    # Mean-reversion component: negative price momentum on 1-hour lag
    mr = -RANK(DELTA(c, 1))
    
    # Trend capture: 10-bar price delta
    trend = RANK(DELTA(c, 10))
    
    # Combine rank-normalized features to prevent dominant outlier influence
    combined = SIGNEDPOWER(stoch + v_conv + mr + trend, 1.2)
    
    # Volatility normalization: penalize high-volatility names using a linear scaler
    vol_scaler = 1.0 / (TS_STD(ret, 20) + 1e-12)
    scaled_signal = RANK(combined * vol_scaler)
    
    # Beta-neutralization: 30-bar lookback for a balance of regime sensitivity and stability
    beta = REGBETA(scaled_signal, mkt, 30)
    resid = scaled_signal - (beta.shift(1) * mkt)
    
    # Final cross-sectional ranking provides a stable distribution
    return RANK(resid)