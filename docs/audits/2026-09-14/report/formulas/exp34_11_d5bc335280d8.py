from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, TS_MAX, TS_MIN, ZSCORE, REGBETA, RANK, EMA, DECAYLINEAR, SIGNEDPOWER, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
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

    # Multi-scale mean reversion normalized by ZSCORE
    mr_short = ZSCORE((c - TS_MEAN(c, 40)) / (TS_STD(c, 40) + 1e-12))
    mr_mid = ZSCORE((c_mid - TS_MEAN(c_mid, 80)) / (TS_STD(c_mid, 80) + 1e-12))
    mr_slow = ZSCORE((c_slow - TS_MEAN(c_slow, 240)) / (TS_STD(c_slow, 240) + 1e-12))

    # Stochastic oscillator
    stoch = ZSCORE(RANK(c_mid - TS_MIN(l, 80)) / (RANK(TS_MAX(h, 80) - TS_MIN(l, 80)) + 1e-12))

    # Volume conviction filter
    v_norm = ZSCORE(RANK(v / (TS_MEAN(v, 80) + 1e-12)))

    # Momentum component
    mom = ZSCORE(RANK(DELTA(c, 10)))

    # Standardized combination: lower weight for slow 240-bar signal to increase responsiveness
    raw_combined = SIGNEDPOWER(0.4 * mr_short + 0.4 * mr_mid + 0.2 * mr_slow + stoch + v_norm + mom, 1.1)

    # Beta-neutralization
    beta_raw = REGBETA(raw_combined, mkt, 20)
    beta = DECAYLINEAR(beta_raw, 10)
    resid = raw_combined - (beta.shift(1) * mkt)

    # Volatility penalty using EMA-smoothed volatility for regime adaptation
    vol_penalty = ZSCORE(EMA(TS_STD(ret, 20), 10))
    final_factor = resid / (1.0 + 0.5 * vol_penalty)

    # Reduced smoothing span (2) to decrease churn while maintaining information horizon
    smoothed_factor = EMA(final_factor, 2)

    return RANK(smoothed_factor)