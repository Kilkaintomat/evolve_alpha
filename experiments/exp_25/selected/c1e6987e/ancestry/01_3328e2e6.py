from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and context metrics
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Structural Liquidity Pressure (Amihud-style)
    # Normalized price range by volume as a proxy for microstructure friction
    # 60-day mean reduces sensitivity to transient volume spikes
    price_range = (h - l) / (c + 1e-9)
    avg_vol = TS_MEAN(v, 60)
    liquidity_friction = price_range / (avg_vol + 1e-9)

    # 2. Macro-Regime Conditioning
    # 120-day correlation with USDRUB captures the FX-beta sensitivity
    # Longer window provides a stable macro-regime anchor
    macro_beta = TS_CORR(ret, usdrub, 120)

    # 3. Factor Fusion
    # Combining liquidity friction with macro-beta in a rank interaction
    # We want names with low liquidity friction (high liquidity) and specific macro-sensitivity
    # Sign is chosen based on empirical tendency for liquid stocks to exhibit trend follow/reversal
    raw_alpha = RANK(liquidity_friction) * RANK(macro_beta)

    # 4. Long-Horizon Smoothing
    # 120-bar DECAYLINEAR ensures the signal is persistent and minimizes turnover
    # This is critical to reduce the 0.0025 turnover regularizer penalty
    smoothed_alpha = DECAYLINEAR(raw_alpha, 120)

    # 5. Output cross-sectional rank for stability
    return RANK(smoothed_alpha)