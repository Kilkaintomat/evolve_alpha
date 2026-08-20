from __future__ import annotations
import pandas as pd
from helper import RANK, TS_CORR, TS_MEAN, TS_STD, DECAYLINEAR, TS_SUM

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Abnormal volume: liquidity spikes relative to 60-day mean
    # Using mean to capture baseline changes
    abnormal_vol = vol / (TS_MEAN(vol, 60) + 1e-9)

    # 2. Parkinson volatility: capture intraday microstructure risk instead of ret std
    # Parkinson range/volatility provides a more stable denominator for signal scaling
    parkinson_vol = (high / (low + 1e-9)).rolling(20).mean()

    # 3. Price-Volume interplay
    # Captures flow-driven trends using 60-day correlation
    pv_corr = TS_CORR(close, vol, 60)

    # 4. Macro-regime multiplier: adjust intensity based on currency trend
    # USDRUB delta helps filter alpha quality during macro-volatility spikes
    regime_tilt = (usdrub.diff(5) > 0).astype(float) * 2.0 - 1.0

    # Combine microstructure signals
    # Use rank to standardize inputs before product to keep values constrained
    raw_alpha = (RANK(abnormal_vol) * pv_corr * regime_tilt) / (parkinson_vol + 1e-9)

    # 5. Persistence: Final smoothing via DECAYLINEAR (90 days)
    # Extends the window to reduce daily turnover and align with 252-day recency requirements
    final_signal = DECAYLINEAR(raw_alpha, 90)

    # Return scaled rank for cross-sectional consistency in the long-only book
    return RANK(final_signal)