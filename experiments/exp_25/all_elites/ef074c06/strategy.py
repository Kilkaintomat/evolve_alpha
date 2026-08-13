from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, TS_MEAN, EMA, SIGN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, liquidity, and context variables
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Normalized price-VWAP divergence
    # Captures mean-reversion pressure relative to volume-weighted pricing
    price_pressure = (c - vwap) / (c + 1e-9)

    # 2. Amihud illiquidity proxy
    # Captures the price impact per unit of volume, indicating execution friction
    amihud = abs(ret) / (turnover + 1e-9)
    liq_signal = 1.0 / (EMA(amihud, 40) + 1e-9)

    # 3. Macro-regime conditioning mask
    # Uses sign-based regime switching instead of raw trend multipliers to avoid noise
    macro_trend = DELTA(usdrub, 40)
    regime_mask = SIGN(macro_trend)

    # 4. Signal Fusion
    # Combine microstructure signals using ZSCORE to balance input variances
    raw_alpha = ZSCORE(price_pressure) * ZSCORE(liq_signal)
    
    # 5. Apply regime mask and smooth
    # EMA provides a responsive decay profile to align with recent microstructure data
    combined_alpha = raw_alpha * regime_mask
    smoothed_alpha = EMA(combined_alpha, 40)

    # 6. Output cross-sectional rank
    # Final ranking ensures stable long-only book execution with minimal churn
    return RANK(smoothed_alpha)