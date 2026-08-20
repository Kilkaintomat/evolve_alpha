from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price components for signal construction
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Momentum: 22-day medium-term trend capture
    mom = (c / c.shift(22)) - 1.0
    
    # 2. Short-term Reversal: 5-day overreaction anomaly
    rev = -((c / c.shift(5)) - 1.0)

    # 3. New Mechanism: Overnight Gap Alpha
    # Measures the gap between close and open to capture overnight information flow
    gap = (o / c.shift(1)) - 1.0
    gap_signal = -gap

    # 4. Liquidity/Volume component: Log volume shock
    log_v = np.log(vol + 1e-9)
    vol_shock = ZSCORE(log_v - TS_MEAN(log_v, 20))

    # 5. Volatility Scaling: Faster decay-adjusted Parkinson range
    # Using DECAYLINEAR to track volatility regime with more responsiveness than simple rolling mean
    parkinson = (np.log(h / (l + 1e-9))**2)
    vol_scale = DECAYLINEAR(parkinson, 20) + 1e-6

    # 6. Integrated signal construction
    # Blending components with weights prioritizing momentum/gap signals
    raw_alpha = (mom * 0.35 + rev * 0.25 + gap_signal * 0.2 + vol_shock * 0.2)

    # 7. Smoothing and Normalization
    # Use DECAYLINEAR to suppress noise and control excessive signal churn
    smoothed = DECAYLINEAR(raw_alpha / vol_scale, 30)

    # 8. Cross-sectional rank output for long-only book
    return RANK(smoothed)