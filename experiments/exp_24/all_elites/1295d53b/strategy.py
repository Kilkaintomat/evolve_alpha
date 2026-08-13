from __future__ import annotations

import pandas as pd

from helper import TS_SUM, TS_STD, EMA, SHIFT, TS_CORR
from seed_pools.ops import GREATER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting core price and volume data for interaction analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Price-Volume Interaction: VWAP-based price pressure (close vs vwap)
    # This measures intra-day price support/resistance levels
    pressure = (close / vwap) - 1.0

    # 2. Volume Flow Analysis: Normalized volume change to identify liquidity shocks
    dv = vol - SHIFT(vol, 1)
    vol_flow = TS_SUM(GREATER(-dv, 0.0), 126) / (TS_SUM(dv.abs(), 126) + 1e-12)

    # 3. Macro Conditioning: Sensitivity to USDRUB trend to make factor regime-aware
    # We use a 126-bar correlation between price pressure and USDRUB as a signal filter
    regime_tilt = TS_CORR(pressure, usdrub, 126)

    # 4. Synthesize base factor with macro tilt for regime specificity
    raw_signal = pressure * vol_flow * regime_tilt

    # 5. Volatility Scaling: Stable ranking using 20-bar trailing standard deviation
    # This prevents high-volatility spikes from dominating the cross-section
    vol_scaler = TS_STD(close, 20)
    scaled_signal = raw_signal / (vol_scaler + 1e-12)

    # 6. Apply EMA smoothing to reduce daily churn and improve turnover-adjusted fitness
    # This preserves the underlying signal while dampening noise-driven entries/exits
    return EMA(scaled_signal, 20)