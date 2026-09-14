from __future__ import annotations
import pandas as pd
from helper import SHIFT, ZSCORE, RANK, REGBETA, EMA, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for calculation
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Price midpoint calculation for trend analysis
    mid = (h + l) / 2
    
    # Momentum component: capture 10-bar price trends to reduce signal decay
    mom = mid - SHIFT(mid, 10)

    # Mean-reversion component: 1-bar delta captures short-term reversals
    rev = -1 * DELTA(mid, 1)

    # Combined signal construction with volatility-based liquidity scaling
    # Using multiplicative scaling (1 - vol_rank) to avoid singularities and outliers
    raw_signal = mom + rev
    range_rank = RANK(h - l)
    vol_rank = RANK(v + 1e-9)
    raw = raw_signal * range_rank * (1.0 - vol_rank)

    # Beta-neutralization with a 60-bar window to provide stable idiosyncratic residuals
    # Using raw - beta * mkt ensures proper orthogonalization to the market index
    beta = REGBETA(raw, mkt, 60)
    resid = raw - beta * mkt

    # Smooth the factor with a 30-bar EMA to reduce turnover and increase signal persistence
    # This balances responsiveness to alpha with the need for lower trading costs
    factor = EMA(resid, 30)

    # Final cross-sectional normalization to stabilize distribution for the ranker
    return ZSCORE(factor)