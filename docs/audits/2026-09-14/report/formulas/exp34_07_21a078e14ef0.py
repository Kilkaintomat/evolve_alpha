from __future__ import annotations
import pandas as pd
from helper import TS_MAX, TS_MIN, ZSCORE, TS_MEAN, REGBETA, LOG, RANK, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Use 90-bar window for stochastic channel to capture trend location
    window = 90
    denom = TS_MAX(h, window) - TS_MIN(lo, window) + 1e-12
    stoch = (c - TS_MIN(lo, window)) / denom

    # Log-transform volume ratio to compress extreme liquidity spikes
    rel_vol = LOG(v / (TS_MEAN(v, 60) + 1e-12) + 1.0)

    # Calculate residual return with 10-bar window for regime adaptation
    beta = REGBETA(ret, mkt, 10)
    residual = ret - (beta.shift(1) * mkt)

    # Rank components individually to prevent scale dominance
    # This ensures each factor contributes uniformly to the final signal
    ranked_stoch = RANK(stoch)
    ranked_vol = RANK(rel_vol)
    ranked_res = RANK(residual)

    # Combine rank-normalized features to form a balanced signal
    combined = ranked_stoch + ranked_vol + ranked_res

    # Apply EMA(3) smoothing to balance signal persistence with information decay
    smoothed = EMA(combined, 3)

    # Final cross-sectional rank normalization for robust selection
    return RANK(ZSCORE(smoothed))