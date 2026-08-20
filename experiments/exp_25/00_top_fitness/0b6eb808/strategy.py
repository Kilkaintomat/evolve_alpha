from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Relative Amihud illiquidity to capture friction
    # Using 20-day window to stay reactive to microstructure shocks
    amihud = (ret.abs() / (v + 1e-6)).rolling(20).mean()
    liquidity_factor = -ZSCORE(amihud)

    # 2. Momentum: 20-day price trend normalized by cross-section
    # Captures persistence while staying within a reasonable window
    price_mom = ZSCORE(c / c.shift(20) - 1.0)

    # 3. Macro Regime: Directional FX interaction
    # Direct exposure to FX moves, reducing reliance on noisy correlation
    fx_diff = usdrub.diff(1)
    macro_factor = ZSCORE(ret.multiply(fx_diff, axis=0))

    # 4. Additive Alpha Integration
    # Prevents one term from dominating via multiplicative scaling
    raw_alpha = liquidity_factor + price_mom + macro_factor

    # 5. Smoothing for Stability: 40-day decay to drop autocorrelation < 0.9
    # This balances responsiveness with the need for turnover control
    smoothed_alpha = DECAYLINEAR(raw_alpha, 40)

    # 6. Cross-sectional Ranking
    return RANK(smoothed_alpha)