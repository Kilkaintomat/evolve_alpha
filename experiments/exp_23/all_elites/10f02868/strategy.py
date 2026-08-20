from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, TS_MEAN, DECAYLINEAR, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and liquidity data to wide format (begin x secid)
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')

    # 1. Macro-Momentum component (20-day trend)
    price_trend = (c - SHIFT(c, 20)) / (SHIFT(c, 1) + 1e-12)
    usd_trend = (usd - SHIFT(usd, 20)) / (SHIFT(usd, 20) + 1e-12)
    macro_sig = price_trend * usd_trend

    # 2. Microstructure component: VWAP-Close spread (reversion signal)
    # Normalized by Amihud Liquidity measure to ensure signal quality
    amihud = (ret.abs() / (val + 1e-12)).rolling(20).mean()
    vwap_spread = (vw - c) / (c + 1e-12) / (amihud + 1e-12)

    # 3. Combine macro-momentum and microstructure signals
    # Volume-weighting filters for participation conviction
    vol_norm = v / (TS_MEAN(v, 20) + 1e-12)
    combined_signal = (macro_sig + vwap_spread) * vol_norm

    # 4. Smoothing to manage turnover and improve stability (20-day window)
    # Addresses the high signal churn observed in simple microstructure signals
    smoothed_signal = DECAYLINEAR(combined_signal, 20)

    # 5. Final cross-sectional ranking
    # Using RANK to ensure stable portfolio weights over time
    return RANK(smoothed_signal)