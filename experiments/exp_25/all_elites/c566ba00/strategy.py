from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_MAX, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for microstructure and trend analysis
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    prev_close = close.shift(1)
    
    # 1. Overnight Gap signal: Capture overnight information
    gap = (open_p - prev_close) / (prev_close + 1e-9)
    # 120-day decay to enforce persistence and reduce churn
    gap_signal = DECAYLINEAR(RANK(gap), 120)
    
    # 2. Abnormal Volume: Normalized liquidity filter for signal quality
    abn_vol = volume / (TS_MEAN(volume, 120) + 1e-9)
    
    # 3. Execution pressure from VWAP-close divergence
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
    pressure_signal = DECAYLINEAR(RANK(vwap_pressure), 120)

    # 4. Trend Exhaustion/Momentum: Distance to 60-day high
    # Signals proximity to resistance/peak behavior
    dist_high = close / (TS_MAX(high, 60) + 1e-9)
    trend_signal = DECAYLINEAR(RANK(dist_high), 120)
    
    # 5. Integrate components and invert sign to align with Rank IC
    # Additive combination ensures robust cross-sectional behavior
    # Signs inverted to correct negative IC identified in diagnostics
    raw_factor = -(gap_signal - pressure_signal + trend_signal) * RANK(abn_vol)
    
    # Final cross-sectional ranking provides a stable long-only signal
    return RANK(raw_factor)