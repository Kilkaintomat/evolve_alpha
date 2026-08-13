from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data and unstack for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    adj_c = panel['adj_close'].unstack('secid')
    c_prev = adj_c.shift(1)

    # 1. Microstructure pressure (Price vs VWAP)
    # Divergence from daily average indicates execution pressure
    div = (c - vwap) / (vwap + 1e-9)

    # 2. Volume-based pressure weight
    # Value/Volume identifies trading intensity; high intensity confirms divergence
    vol_weight = val / (vol + 1e-9)
    
    # 3. Overnight Gap component (mean reversion)
    # Gaps often reflect liquidity imbalances that revert during the day
    gap_rev = -(o - c_prev) / (c_prev + 1e-9)

    # 4. Volatility Scaling (Parkinson range)
    # Uses (log(H/L)^2)/(4*log(2)) to estimate intraday volatility; lower signal weight in high vol
    parkinson_vol = (np.log(h / l + 1e-9) ** 2) / (4 * np.log(2))
    vol_norm = 1.0 / (parkinson_vol.rolling(20).mean() + 1e-9)
    
    # 5. Combined raw signal construction
    # Interaction of intraday execution pressure, overnight gap reversion, and volatility scaling
    raw_signal = ZSCORE((div * vol_weight) + gap_rev) * vol_norm

    # 6. Apply smoothing to manage turnover
    # DECAYLINEAR(20) provides a balance between responsiveness and stability
    smoothed_factor = DECAYLINEAR(raw_signal, 20)

    # 7. Return cross-sectional rank for long-only eligibility
    return RANK(smoothed_factor)