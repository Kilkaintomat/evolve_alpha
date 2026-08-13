from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for cross-sectional operations
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure: Amihud-style liquidity impact metric
    # Use magnitude of returns scaled by ruble turnover to estimate price impact.
    # This captures how much volume is required to move price, a friction signal.
    illiquidity = np.abs(ret) / (v + 1e-6)
    
    # 2. Abnormal Volume: Liquidity-weighting
    # Normalize turnover relative to the 60-day moving average.
    # This helps distinguish between structural liquidity and transient spikes.
    avg_vol = TS_MEAN(v, 60)
    vol_anomaly = v / (avg_vol + 1e-6)
    
    # 3. Signal Construction: Friction * Liquidity
    # High illiquidity stocks with low relative volume often signal microstructure decay.
    # We invert the illiquidity to favor high-liquidity, low-impact paths.
    raw_signal = vol_anomaly / (TS_MEAN(illiquidity, 20) + 1e-6)
    
    # 4. Smoothing: Decay-weighted integration
    # 60-day DECAYLINEAR provides persistence, filtering out transient noisy signals
    # and significantly reducing the annual signal turnover.
    smoothed_signal = DECAYLINEAR(raw_signal, 60)
    
    # 5. Final Ranking: Stability for the long-only book
    # RANK ensures cross-sectional consistency and robustness against price outliers.
    return RANK(smoothed_signal)