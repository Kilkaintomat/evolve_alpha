from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, TS_MAX, TS_MIN, ZSCORE, REGBETA, RANK, EMA, DECAYLINEAR, SIGNEDPOWER, DELTA, TS_SUM

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input data for vectorized cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Multi-scale EMA to capture different regimes with faster convergence
    c_fast = EMA(c, 20)
    c_mid = EMA(c, 40) 

    # Multi-scale mean reversion using ZSCORE for cross-sectional normalization
    mr_short = ZSCORE((c - TS_MEAN(c, 20)) / (TS_STD(c, 20) + 1e-12))
    mr_mid = ZSCORE((c_mid - TS_MEAN(c_mid, 40)) / (TS_STD(c_mid, 40) + 1e-12))
    
    # Long-term regime proxy replacing redundant 120-EMA
    trend = RANK(TS_SUM(ret, 250))

    # Rank-based stochastic oscillator with reduced window for reactivity
    stoch = RANK(c_mid - TS_MIN(l, 40)) / (RANK(TS_MAX(h, 40) - TS_MIN(l, 40)) + 1e-12)

    # Relative volume conviction filter
    v_norm = ZSCORE(RANK(v / (TS_MEAN(v, 40) + 1e-12)))

    # Short-term momentum component for style diversification
    mom = RANK(DELTA(c, 5))

    # Non-linear combination using SIGNEDPOWER to amplify high-conviction signal intensity
    # Reduced exponent to 0.9 to decrease sensitivity to noise
    raw_combined = SIGNEDPOWER(mr_short + mr_mid + trend + RANK(stoch) + v_norm + mom, 0.9)

    # Beta-neutralization using DECAYLINEAR to weight recent beta regimes more heavily
    beta_raw = REGBETA(raw_combined, mkt, 30)
    beta = DECAYLINEAR(beta_raw, 10)
    resid = raw_combined - (beta.shift(1) * mkt)

    # Volatility penalty using ZSCORE of relative volatility, aligned to 10-bar rebalance horizon
    vol_penalty = ZSCORE(TS_STD(ret, 10))
    final_factor = resid / (1.0 + 0.5 * vol_penalty)

    # Final cross-sectional rank for stable, normalized output distribution
    return RANK(final_factor)