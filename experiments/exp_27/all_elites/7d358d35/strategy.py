from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack pricing primitives for signal construction
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Short-term mean reversion: capture price over-extension
    # Use 5-day window to detect local reversal-prone extremes
    reversion = -TS_RANK(ret, 5)

    # 2. Information gap: capture overnight price discovery
    # Normalize cross-sectionally to ensure consistency
    overnight_gap = RANK(open_p / close.shift(1) - 1)

    # 3. Microstructure: Normalized Parkinson range volatility
    # Used to weight the signal, reducing influence in high-noise periods
    parkinson = (np.log(high / (low + 1e-9))**2 / (4 * np.log(2))).rolling(20).mean().pow(0.5)
    vol_weight = 1.0 / (parkinson + 1e-6)

    # 4. Composite signal generation
    # Combine reversal and gap signals weighted by inverse volatility
    # This reduces style correlation by moving away from pure momentum
    raw_signal = (reversion + overnight_gap) * vol_weight

    # 5. Temporal Decay: 15-bar decay for increased responsiveness
    # Reduced from 60 to decrease autocorrelation and improve IC decay
    smoothed = DECAYLINEAR(raw_signal, 15)

    # Final ranking for optimal cross-sectional projection
    return RANK(smoothed)