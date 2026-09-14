from __future__ import annotations
import pandas as pd
from helper import TS_MAX, TS_MIN, ZSCORE, TS_MEAN, REGBETA, LOG, RANK, DECAYLINEAR, TS_RANK, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and index data for factor construction
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Use a 45-bar window for stochastic channel to improve responsiveness
    window = 45
    denom = TS_MAX(h, window) - TS_MIN(lo, window) + 1e-12
    stoch = (c - TS_MIN(lo, window)) / denom

    # LOG normalization for volume to dampen extreme spikes
    rel_vol = LOG(v / (TS_MEAN(v, window) + 1e-12) + 1.0)

    # Idiosyncratic residual calculation using 20-bar beta
    beta = REGBETA(ret, mkt, 20)
    residual = ret - beta.shift(1) * mkt

    # Reversal component to improve style diversification and counter momentum bias
    reversal = -TS_RANK(ret, 5)

    # Combine components with non-linear SIGNEDPOWER scaling to ensure robustness.
    # Apply ZSCORE to residual to prevent it from dominating the combined alpha signal.
    raw_combined = SIGNEDPOWER(stoch, 0.5) + SIGNEDPOWER(rel_vol, 0.5) + ZSCORE(residual) + reversal

    # Apply DECAYLINEAR(10) to smooth the signal; increased window length reduces turnover and churn.
    smoothed_combined = DECAYLINEAR(raw_combined, 10)

    # Final ranking for cross-sectional robustness
    return RANK(ZSCORE(smoothed_combined))