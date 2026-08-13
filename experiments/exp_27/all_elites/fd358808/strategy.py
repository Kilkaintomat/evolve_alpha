from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for vectorised operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close = panel['close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    prev_close = close.shift(1)

    # 1. Overnight Gap Reversal (Asymmetric)
    # Captures news overreaction reversals; gap is directional and normalized to filter noise.
    gap = (open_p / prev_close) - 1
    gap_signal = -1 * gap  # Negative sign expects reversal of the overnight gap

    # 2. Dynamic Volatility-Volume Normalization (Parkinson range)
    # Dynamic scaling using current-to-median volume ratio to neutralize turnover-driven shocks.
    parkinson_vol = (np.log(high / (low + 1e-9) + 1e-9)**2) / (4 * np.log(2))
    vol_norm = parkinson_vol.rolling(60).mean().pow(0.5) + 1e-6
    v_ratio = volume / TS_MEAN(volume, 60).clip(lower=1e6)
    
    # Scale signal by volatility and volume influence to weight by liquidity risk
    raw_signal = gap_signal / (vol_norm * np.sqrt(v_ratio + 1e-6))
    
    # 3. Temporal smoothing (60-bar DECAYLINEAR to enforce low churn)
    # Longer window stabilizes rank autocorrelation and reduces turnover regularizer impact.
    smoothed = DECAYLINEAR(raw_signal, 60)
    
    # 4. Cross-sectional normalization for B2 projection
    # ZSCORE(RANK) ensures the factor is well-behaved for residual beta-neutral construction.
    return ZSCORE(RANK(smoothed))