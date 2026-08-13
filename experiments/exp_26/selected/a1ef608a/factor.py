from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional processing
    # Using adjusted close for returns and volume for flow analysis
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Microstructure Filter: Corwin-Schultz Spread (5d)
    # Identifies liquidity friction; acts as a noise filter for low-conviction names
    ratio = (np.log(h / (l + 1e-9)))**2
    beta = ratio.rolling(5).mean()
    gamma = (np.log(h.rolling(2).max().clip(1e-9) / l.rolling(2).min().clip(1e-9)))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))

    # 2. Flow Conviction: Volume-Return Correlation (60d)
    # Tracks institutional flow persistence; prevents noise-driven reversal signals
    ret = (c / c_prev) - 1.0
    conviction = CORR(ret, v, 60)

    # 3. Microstructure Components: Gap and Intraday Drift
    # Decomposing the price return into distinct informational segments
    gap = np.log(o / c_prev)
    intraday = np.log(c / o)

    # 4. Additive Alpha Synthesis: Combining flow, microstructure, and liquidity
    # Additive structure prevents component nullification found in multiplicative designs
    # Sign choices based on microstructure mean-reversion anomalies
    raw_alpha = RANK(conviction) - RANK(gap) - RANK(intraday)

    # 5. Liquidity-based signal gating
    # Damping signals in high-spread (low-liquidity) environments to preserve IC
    gated_alpha = raw_alpha / (1.0 + RANK(spread))

    # 6. Smoothing: 60-day EMA to control turnover
    # Reduces excess churning and aligns with targeted low-turnover regime
    smoothed_alpha = EMA(gated_alpha, 60)

    # 7. Final cross-sectional normalization for stable execution
    return RANK(smoothed_alpha)