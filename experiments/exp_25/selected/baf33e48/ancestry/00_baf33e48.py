from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, TS_MEAN, CORR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Overnight gap component; normalized via RANK to manage extreme moves
    gap = (o - c.shift(1)) / (c.shift(1) + 1e-9)
    gap_score = RANK(gap)

    # 2. ZSCORE-standardized Amihud illiquidity to prevent noise dominance
    illiquidity = (h - l) / (val + 1e-9)
    liquidity_score = ZSCORE(illiquidity)
    
    # 3. Volume-Price correlation as a new exhaustion mechanism
    # High positive correlation indicates momentum exhaustion, contrary to trend-following
    vp_corr = CORR(v, ret, 20)
    
    # 4. Momentum conditioned on volume-price exhaustion
    # Capture persistence while scaling by the volume-price correlation exhaustion signal
    price_mom = RANK(c / c.shift(20) - 1.0)
    signal = price_mom * (1.0 - RANK(vp_corr))
    
    # 5. Integrate alpha; use ZSCORE-based liquidity dampening to avoid illiquid traps
    # Shortened decay (10) improves reaction speed to microstructure friction
    raw_alpha = (signal + gap_score) / (1.0 + liquidity_score)
    smoothed_alpha = DECAYLINEAR(raw_alpha, 10)
    
    # 6. Rank output for long-only book stability
    return RANK(smoothed_alpha)