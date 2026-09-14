from __future__ import annotations
import pandas as pd
from helper import SHIFT, ZSCORE, RANK, REGBETA, EMA, DELTA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for calculation
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Calculate price midpoint to capture directional movement
    mid = (h + l) / 2

    # 1. Momentum Component: 5-bar shift captures intraday trend velocity
    # Use SIGNEDPOWER to prioritize high-conviction moves and dampen lower-conviction noise
    momentum = SIGNEDPOWER(mid - SHIFT(mid, 5), 2)

    # 2. Mean-Reversion Component: 1-bar delta captures short-term reversals
    # Increase weight relative to momentum to diversify signal and improve RankIC
    mean_reversion = -1.0 * SIGNEDPOWER(DELTA(mid, 1), 2)

    # Combine trend and reversion components with an updated weighting
    # The mix balances persistence with reactive alpha
    raw_signal = momentum + 1.0 * mean_reversion

    # Normalize intraday range and volume by RANK to mitigate outlier impact
    range_rank = RANK(h - l)
    vol_rank = RANK(v + 1e-9)
    
    # 3. Apply liquidity-adjusted scaling using volume rank (rewarding liquidity)
    # This replaces the previous harmful (1.0 - vol_rank) logic
    raw = raw_signal * range_rank * vol_rank

    # 4. Market Neutralization: Estimate beta and remove systemic market exposure
    # Reduce REGBETA window from 50 to 30 for faster regime adaptation
    beta = REGBETA(raw, mkt, 30)
    resid = raw - SHIFT(beta, 1) * mkt

    # 5. Smooth the factor with a more responsive window (EMA 12 instead of SMA_CN 25)
    # This reduces signal lag and lowers factor autocorrelation
    factor = EMA(resid, 12)

    # Apply cross-sectional ZSCORE to stabilize factor distribution and improve RankIC
    return ZSCORE(factor)