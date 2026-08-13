from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, DECAYLINEAR, TS_STD, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primitives and unstack for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Improved volatility estimation using Parkinson range
    # Parkinson range uses high/low to capture intraday dispersion more robustly than close-to-close std
    parkinson_vol = np.sqrt(np.log(high / low + 1e-9)**2 / (4 * np.log(2)))
    vol_adj = TS_MEAN(parkinson_vol, 20) + 1e-6

    # 2. Microstructure: VWAP pressure (mean reversion)
    vwap_pressure = (close / vwap - 1) / vol_adj

    # 3. Volatility-adjusted overnight gap (information risk)
    # Normalize gap by its own 20-bar volatility to filter noise
    raw_gap = (open_p / SHIFT(close, 1)) - 1
    gap = raw_gap / (TS_STD(raw_gap, 20) + 1e-6)

    # 4. Macro-regime interaction
    # Use 20-day USDRUB trend to capture liquidity-sensitive regimes
    macro_trend = (usdrub / SHIFT(usdrub, 20)) - 1
    
    # 5. Hybrid signal construction
    # Combine microstructure and macro signals, interaction captures regime-dependent inefficiencies
    raw_signal = (vwap_pressure + gap) * (1 + macro_trend)

    # 6. Smoothing to reduce churn and meet turnover constraints
    # DECAYLINEAR(60) provides a robust persistence profile for institutional alpha
    smoothed_signal = DECAYLINEAR(raw_signal, 60)

    # 7. Final cross-sectional ranking
    # Normalize for stable beta-neutral projection and distribution consistency
    return ZSCORE(RANK(smoothed_signal))