from __future__ import annotations
import pandas as pd
from helper import TS_MAX, TS_MIN, REGBETA, ZSCORE, TS_STD, RANK, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Dual-scale stochastic oscillator to capture mean-reversion and trend (20/90)
    fast_stoch = (c - TS_MIN(lo, 20)) / (TS_MAX(h, 20) - TS_MIN(lo, 20) + 1e-12)
    slow_stoch = (c - TS_MIN(lo, 90)) / (TS_MAX(h, 90) - TS_MIN(lo, 90) + 1e-12)
    stoch = 0.5 * (fast_stoch + slow_stoch)

    # Momentum component with longer EMA to reduce rapid signal decay
    mom = (c - EMA(c, 60)) / (TS_STD(c, 60) + 1e-12)

    # Non-linear combination to improve cross-sectional dispersion
    # Using rank product to dampen outliers and reinforce consensus signals
    raw_signal = RANK(stoch) * RANK(mom)

    # Smoothed volatility scaler using median-proxied approach via EMA of STD
    vol_scaler = 1.0 / (EMA(TS_STD(ret, 40), 30) + 1e-12)
    scaled_signal = raw_signal * vol_scaler

    # Beta-neutralization with increased window (100) for regime-stable idiosyncratic alpha
    beta = REGBETA(scaled_signal, mkt, 100)
    neutral_signal = scaled_signal - (beta.shift(1) * mkt)

    # Final cross-sectional normalization
    return ZSCORE(neutral_signal)