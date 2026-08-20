from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MAX, TS_CORR, TS_MEAN, TS_RANK, DECAYLINEAR
from seed_pools.ops import INDNEUTRALIZE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price and volume components
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    sec = panel['sector'].unstack('secid')
    
    # Decomposition: Intraday move vs Overnight gap
    intraday = (c - o) / (o + 1e-12)
    gap = (o - c.shift(1)) / (c.shift(1) + 1e-12)
    
    # Parkinson Range for volatility scaling
    parkinson = (h / l).apply(lambda x: x.rolling(20).apply(lambda y: (y.apply(lambda z: z**2).mean())**0.5))
    
    # Liquidity filter: 40-day average volume neutralized by sector
    adv = INDNEUTRALIZE(TS_MEAN(val, 40), sec)
    
    # Structural Momentum: 20-day decay-weighted momentum
    momentum = DECAYLINEAR(c, 20) / (c.shift(20) + 1e-12)
    
    # Combine gap alpha and momentum with liquidity weighting
    # We prioritize names with higher turnover and lower relative volatility
    liquidity_weight = RANK(adv)
    vol_penalty = 1.0 / (parkinson.clip(0.01, 10.0))
    
    # Signal formation: Rank the mix of momentum and gap reversal
    # Using a 20-bar window for stability to reduce turnover
    signal = (RANK(momentum) + RANK(gap) * -0.5) * liquidity_weight * vol_penalty
    
    return RANK(signal)