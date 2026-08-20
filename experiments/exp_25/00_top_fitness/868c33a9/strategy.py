from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_STD, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract input data for structural liquidity and momentum analysis
    close = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Structural Illiquidity Metric (Amihud-style)
    # Captures cost of liquidity, a persistent risk premium factor.
    # Using 20-day mean to smooth daily return-to-value fluctuations.
    illiquid = np.abs(ret) / (val + 1e-6)
    illiquidity_score = TS_MEAN(illiquid, 20)
    
    # 2. Long-term Momentum Anchor
    # Captures trend persistence, used as a gate for illiquidity premium.
    # 126-bar return provides a stable regime bias.
    momentum = (close / SHIFT(close, 126)) - 1.0
    
    # 3. Combine components into a stable alpha
    # We want stocks with high illiquidity (risk premium) and positive momentum.
    raw_alpha = momentum * illiquidity_score
    
    # 4. Signal Persistence via DECAYLINEAR
    # 126-bar decay window stabilizes ranking and lowers annual turnover
    # required to meet fitness benchmarks in high-churn environments.
    smoothed_alpha = DECAYLINEAR(raw_alpha, 126)
    
    # 5. Final Cross-Sectional Ranking
    # Bounded output ensures stable long-only book formation.
    return RANK(smoothed_alpha)