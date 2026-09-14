from __future__ import annotations
import pandas as pd
from helper import SHIFT, ZSCORE, REGBETA, EMA, RANK, DELTA, SIGNEDPOWER, TS_STD, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for calculation, aligned by secid
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # 1. Market-Neutral Residual Momentum
    # Reduced REGBETA to 60 to allow faster adaptation to beta regime shifts
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - SHIFT(beta, 1) * mkt
    
    # 2. Diversified Trend Persistence
    # Shortened horizons to 60/10 to capture faster trends, reweighted for agility
    mom_long = EMA(SIGNEDPOWER(resid_ret, 0.5), 60)
    mom_short = EMA(SIGNEDPOWER(resid_ret, 0.5), 10)
    mom = 0.4 * mom_long + 0.6 * mom_short

    # 3. Dynamic Multi-Scale Mean-Reversion
    # Swapped 20-bar delta for 5-bar delta to capture short-term intraday reversals
    rev = -0.4 * DELTA(ret, 2) - 0.3 * DELTA(ret, 5)

    # 4. Component Normalization
    # Combined signals via ZSCORE for consistent cross-sectional scaling
    raw_combined = 0.5 * ZSCORE(mom) + 0.5 * ZSCORE(rev)

    # 5. Liquidity-Adjusted Volatility Scaling
    # Normalize by high-low volatility and log-dampened volume-based liquidity
    # LOG prevents volume spikes from distorting the denominator
    vol_scale = RANK(TS_STD(h - l, 15)) / (RANK(LOG(EMA(v, 20) + 1e-9)) + 1e-9)

    # 6. Agility-Focused Smoothing
    # Reduced final EMA span to 8 to improve responsiveness and reduce autocorrelation
    factor = EMA(raw_combined * vol_scale, 8)

    # 7. Final Cross-sectional Normalization
    # ZSCORE ensures stable ranking for B2 projection
    return ZSCORE(factor)