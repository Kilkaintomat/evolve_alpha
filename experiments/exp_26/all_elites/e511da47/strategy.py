from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, EMA, ZSCORE, SHIFT, SIGN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional operations
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Multi-horizon momentum to capture diverse decay stages
    # Using multiple windows improves ICIR by capturing trends at different speeds
    mom1 = (c / SHIFT(c, 20)) - 1
    mom2 = (c / SHIFT(c, 60)) - 1
    mom3 = (c / SHIFT(c, 120)) - 1
    momentum = (mom1 + mom2 + mom3) / 3

    # 2. Abnormal volume using rank normalization to prevent outlier dominance
    # RANK ensures liquidity-backed moves are compared relatively across the cross-section
    avg_v = TS_MEAN(v, 60)
    abnormal_vol = (v / (avg_v + 1e-9)).rank(axis=1)

    # 3. Macro regime filter: SIGN(DELTA) captures structural shifts without FX noise
    # This creates a binary signal for regime-based risk modulation
    regime_filter = SIGN(DELTA(usdrub, 60))

    # 4. Combined signal: Momentum * Volume * Regime
    # Interaction term prioritized to capture volume-supported trends only when macro allows
    raw_alpha = momentum * abnormal_vol * regime_filter

    # 5. Smoothing: Increased span to 60 to reduce turnover-related regularizer costs
    # Slowing the signal improves the BETA-NEUTRAL book consistency (autocorr management)
    smoothed_alpha = EMA(raw_alpha, 60)

    # 6. Final cross-sectional normalization for stable, robust ranking
    return ZSCORE(smoothed_alpha)