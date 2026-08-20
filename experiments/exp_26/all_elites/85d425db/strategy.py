from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, ZSCORE, RANK, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    prev_c = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Normalized close-vwap divergence
    # Measures intraday liquidity imbalances; ZSCORE ensures cross-sectional stability
    pressure = ZSCORE((c - vwap) / (c + 1e-9))

    # 2. Overnight Gap: Captures informational drift
    # Using open/close gap as an additional alpha component
    gap = (o / (prev_c + 1e-9)) - 1.0

    # 3. Volume-weighted trend (20-day)
    # Captures momentum components better than raw return by filtering noise
    vw_trend = ZSCORE(EMA(ret * vol, 20) / (EMA(vol, 20) + 1e-9))

    # 4. Parkinson-range volatility scaling
    # Provides a noise-robust measure to down-weight high-volatility, low-conviction periods
    parkinson_vol = (h / (l + 1e-9))**2
    vol_scale = 1.0 / (EMA(parkinson_vol, 20) + 1e-9)

    # 5. Macro Regime Gating: Soft regime multiplier based on USDRUB trend
    # Shifted to 30 days to better match decay horizon and capture regime shifts
    fx_trend = (usdrub / usdrub.shift(30) - 1.0)
    regime_mod = np.tanh(10.0 * fx_trend)

    # 6. Composite signal generation
    # Combine components; note the signs target mean-reversion in pressure and momentum in trend
    raw_signal = (-0.5 * pressure + 0.5 * vw_trend + 0.5 * gap) * regime_mod * vol_scale

    # 7. Final smoothing (45-day EMA)
    # Increased smoothing window to reduce signal churn and transaction costs
    smoothed = EMA(raw_signal, 45)

    # Return Z-score to force alignment for projection-based beta-neutral book
    return ZSCORE(smoothed)