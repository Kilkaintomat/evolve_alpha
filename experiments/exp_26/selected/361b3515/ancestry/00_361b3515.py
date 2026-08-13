from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional processing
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
    # Corwin-Schultz estimate of the bid-ask spread
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))

    # 2. Flow Conviction: Volume-Return Correlation (60d)
    # Tracks institutional flow persistence as a sentiment proxy
    ret = (c / c_prev) - 1.0
    conviction = CORR(ret, v, 60)

    # 3. Intraday Drift and Momentum components
    gap = np.log(o / c_prev)
    intraday = np.log(c / o)

    # 4. Refined Alpha Synthesis: Interaction between flow conviction and microstructure friction
    # Using spread as a non-linear gate for conviction signals to improve IC reliability
    raw_alpha = (RANK(conviction) - RANK(gap) - RANK(intraday)) / (1.0 + RANK(spread))

    # 5. Smoothing: 10-day EMA to improve signal agility vs 60d
    # Captures faster alpha decay and improves RankIC stability
    smoothed_alpha = EMA(raw_alpha, 10)

    # 6. Final cross-sectional normalization via RANK for stable execution
    return RANK(smoothed_alpha)