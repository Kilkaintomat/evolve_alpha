from __future__ import annotations
import pandas as pd
from helper import TS_MAX, TS_MIN, REGBETA, ZSCORE, TS_STD, RANK, EMA, TS_SKEW

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Dual-scale stochastic oscillator (20/90) to capture mean-reversion and trend
    fast_stoch = (c - TS_MIN(lo, 20)) / (TS_MAX(h, 20) - TS_MIN(lo, 20) + 1e-12)
    slow_stoch = (c - TS_MIN(lo, 90)) / (TS_MAX(h, 90) - TS_MIN(lo, 90) + 1e-12)
    stoch = 0.5 * (fast_stoch + slow_stoch)

    # Momentum component with longer EMA to reduce rapid signal decay
    mom = (c - EMA(c, 60)) / (TS_STD(c, 60) + 1e-12)

    # Use TS_SKEW of momentum to capture tail-risk reversals rather than simple multiplication
    # This increases signal non-linearity and dispersion
    skew_mom = TS_SKEW(mom, 30)
    raw_signal = RANK(stoch) + RANK(skew_mom)

    # Smoothed volatility scaler using EMA of STD to reduce signal noise
    vol_scaler = 1.0 / (EMA(TS_STD(ret, 40), 30) + 1e-12)
    scaled_signal = raw_signal * vol_scaler

    # Beta-neutralization with a more reactive 60-bar window for better hourly regime tracking
    beta = REGBETA(scaled_signal, mkt, 60)
    neutral_signal = scaled_signal - (beta.shift(1) * mkt)

    # Final signal smoothing with EMA to enforce factor persistence and reduce churn
    smoothed_signal = EMA(neutral_signal, 10)

    # Cross-sectional normalization for stable positioning
    return ZSCORE(smoothed_signal)