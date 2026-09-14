from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, TS_MAX, TS_MIN, ZSCORE, REGBETA, RANK, EMA, SIGNEDPOWER, DELTA, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Capture mean reversion with multi-scale windows
    mr_short = ZSCORE((c - TS_MEAN(c, 20)) / (TS_STD(c, 20) + 1e-12))
    mr_mid = ZSCORE((EMA(c, 60) - TS_MEAN(EMA(c, 60), 60)) / (TS_STD(EMA(c, 60), 60) + 1e-12))

    # Add momentum component for style diversification
    mom = ZSCORE(DELTA(c, 5))

    # Stochastic oscillator (30 bars) for regime context
    stoch = RANK(c - TS_MIN(l, 30)) / (RANK(TS_MAX(h, 30) - TS_MIN(l, 30)) + 1e-12)

    # Liquidity-aware volume normalization
    v_norm = ZSCORE(RANK(v / (TS_MEAN(v, 60) + 1e-12)))

    # Weighted signal combination using non-linear amplification
    raw_combined = SIGNEDPOWER(0.5 * mr_short + 0.3 * mr_mid + 0.4 * mom + 0.4 * RANK(stoch) + 0.2 * v_norm, 1.2)

    # Beta-neutralization with 30-bar window for stable regime estimation
    beta = REGBETA(raw_combined, mkt, 30)
    resid = raw_combined - (beta.shift(1) * mkt)

    # Smooth residual to reduce turnover churn
    smoothed_resid = EMA(resid, 2)

    # Volatility penalty using a smooth logarithmic transform to avoid binary jumps
    vol_penalty = LOG(1.0 + TS_STD(ret, 20))
    final_factor = smoothed_resid / (1.0 + 0.5 * vol_penalty)

    # Return final ranked factor for stable cross-sectional positioning
    return RANK(final_factor)