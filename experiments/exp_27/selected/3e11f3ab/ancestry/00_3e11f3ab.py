from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing primitives
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    prev_close = close.shift(1)

    # 1. Overnight Gap: Capture overnight price discovery inefficiency
    # This is a direct source of microstructure alpha not captured by intraday volume
    gap = (open_p / prev_close) - 1

    # 2. Parkinson Range Volatility (10-bar):
    # Captures intraday volatility extremes; use to gate the gap signal
    # Parkinson range is a more efficient estimator of vol than standard deviation
    parkinson_vol = np.sqrt(np.log(high / low)**2 / (4 * np.log(2)))
    vol_gate = parkinson_vol.rolling(10).mean()
    
    # 3. Inverse Volatility Scaling:
    # Penalize high-volatility regimes where signals are noisy
    # 1e-9 added for numerical stability
    quality_factor = 1.0 / (vol_gate + 1e-9)

    # 4. Interaction-based Composite:
    # Multiply the overnight gap by the quality score to prioritize stable regimes
    # No DECAYLINEAR to avoid damping the short-term signal response
    raw_signal = RANK(gap) * RANK(quality_factor)

    # 5. Final Cross-Sectional ZSCORE:
    # Standardize the output for the beta-neutral book projection engine
    return ZSCORE(raw_signal)