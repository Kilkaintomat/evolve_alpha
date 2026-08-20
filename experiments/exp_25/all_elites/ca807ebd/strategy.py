from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Normalized price divergence to capture mean-reversion
    # Using vwap as a benchmark for local execution price quality
    price_pressure = (c - vwap) / (c + 1e-9)

    # 2. Trend: 60-day return momentum to capture structural price persistence
    # Longer lookback aligns with persistent alpha requirements
    mom_60 = (c / c.shift(60)) - 1.0

    # 3. Macro-Conditioning: Sensitivity to currency shocks
    # Correlation with USDRUB provides regime-specific tilts
    fx_tilt = CORR(ret, usdrub.diff(), 60)

    # 4. Persistence Enforcement: Multi-stage decay to minimize churn
    # 120-bar decay ensures signals are not over-trading current noise
    signal_raw = (RANK(price_pressure) + RANK(mom_60)) * fx_tilt
    smoothed_alpha = DECAYLINEAR(signal_raw, 120)

    # 5. Final Ranking: Cross-sectional projection for stable book selection
    # Standard ranking aligns with long-only constraints and reduces impact of outliers
    return RANK(smoothed_alpha)