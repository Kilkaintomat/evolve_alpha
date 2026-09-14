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

    # Weighted ensemble of mean reversion components (0.5/0.3/0.2) to prioritize short-term alpha
    mr_ensemble = 0.5 * mr_short + 0.3 * mr_mid + 0.2 * mr_slow

    # Rank-based stochastic oscillator for regime identification
    stoch = RANK(c_mid - TS_MIN(l, 80)) / (RANK(TS_MAX(h, 80) - TS_MIN(l, 80)) + 1e-12)

    # Relative volume conviction filter
    v_norm = ZSCORE(RANK(v / (TS_MEAN(v, 80) + 1e-12)))

    # Momentum component
    mom = RANK(DELTA(c, 10))

    # Non-linear combination using SIGNEDPOWER (exponent 0.8) to balance sensitivity and robustness
    raw_combined = SIGNEDPOWER(mr_ensemble + RANK(stoch) + v_norm + mom, 0.8)

    # Beta-neutralization with synchronized 20-bar windows
    beta_raw = REGBETA(raw_combined, mkt, 20)
    beta = DECAYLINEAR(beta_raw, 20)
    resid = raw_combined - (beta.shift(1) * mkt)

    # Volatility penalty using 20-bar window for stable risk-scaling
    vol_penalty = ZSCORE(TS_STD(ret, 20))
    final_factor = resid / (1.0 + 0.5 * vol_penalty)

    # Return final rank for stable, normalized output distribution
    return RANK(final_factor)