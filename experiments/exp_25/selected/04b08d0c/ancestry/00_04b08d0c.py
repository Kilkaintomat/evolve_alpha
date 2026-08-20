from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, TS_MEAN, DELTA, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for microstructure calculation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap to measure overnight sentiment
    gap = (o / SHIFT(c, 1)) - 1.0
    
    # 2. Microstructure: Price-VWAP divergence (mean-reversion pressure)
    # We use a 1e-9 epsilon to prevent division by zero gracefully
    price_pressure = (c - vwap) / (vwap + 1e-9)

    # 3. Liquidity: Abnormal turnover smoothed and capped to prevent spikes
    # CLIP ensures that extreme volume days do not skew the cross-sectional rank
    avg_vol = TS_MEAN(v, 60)
    abnormal_vol = (v / (avg_vol + 1e-9)).clip(0, 5.0)

    # 4. Composite signal creation: Multiplicative interaction
    # We weight the gap and price pressure by the abnormal volume rank
    # This ensures signals are high-conviction only when volume deviates from the norm
    liquidity_weight = RANK(abnormal_vol)
    raw_signal = (ZSCORE(gap) + ZSCORE(price_pressure)) * liquidity_weight

    # 5. Temporal smoothing: DECAYLINEAR(40) maintains responsiveness
    # Lower window than previous 90 to improve IC decay horizon
    smoothed_alpha = DECAYLINEAR(raw_signal, 40)

    # 6. Return cross-sectional rank for stable long-only book execution
    return RANK(smoothed_alpha)