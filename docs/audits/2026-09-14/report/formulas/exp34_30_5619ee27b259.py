from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, TS_MAX, TS_MIN, ZSCORE, REGBETA, RANK, EMA, DECAYLINEAR, SIGNEDPOWER, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input data for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Multi-scale EMA to capture different regimes
    c_fast = EMA(c, 40)
    c_mid = EMA(c, 80)
    c_slow = EMA(c, 240)

    # Multi-scale mean reversion normalized by cross-sectional ZSCORE
    mr_short = ZSCORE((c - TS_MEAN(c, 40)) / (TS_STD(c, 40) + 1e-12))
    mr_mid = ZSCORE((c_mid - TS_MEAN(c_mid, 80)) / (TS_STD(c_mid, 80) + 1e-12))
    mr_slow = ZSCORE((c_slow - TS_MEAN(c_slow, 240)) / (TS_STD(c_slow, 240) + 1e-12))

    # Rank-based stochastic oscillator for regime identification
    stoch = RANK(c_mid - TS_MIN(l, 80)) / (RANK(TS_MAX(h, 80) - TS_MIN(l, 80)) + 1e-12)

    # Relative volume conviction filter
    v_norm = ZSCORE(RANK(v / (TS_MEAN(v, 80) + 1e-12)))

    # Momentum component
    mom = RANK(DELTA(c, 10))

    # Weighted combination: prioritize short-term mr_short to improve responsiveness
    # Exponent reduced to 1.0 to minimize outlier influence (policy bias reduction)
    raw_combined = SIGNEDPOWER(1.5 * mr_short + 1.0 * mr_mid + 0.5 * mr_slow + RANK(stoch) + v_norm + mom, 1.0)

    # Beta-neutralization with 10-bar windows to reduce residual market drift and align with horizon
    beta_raw = REGBETA(raw_combined, mkt, 10)
    beta = DECAYLINEAR(beta_raw, 10)
    resid = raw_combined - (beta.shift(1) * mkt)

    # Volatility penalty using 20-bar window for stable risk-scaling
    vol_penalty = ZSCORE(TS_STD(ret, 20))
    final_factor = resid / (1.0 + 0.5 * vol_penalty)

    # Smoothing span reduced from 2 to 1 to reduce information decay and improve responsiveness
    smoothed_factor = EMA(final_factor, 1)

    # Final cross-sectional rank for stable, normalized output distribution
    return RANK(smoothed_factor)