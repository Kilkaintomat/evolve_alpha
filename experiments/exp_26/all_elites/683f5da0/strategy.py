from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, SHIFT, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide panels for vectorized cross-sectional operations
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    t = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Price Pressure: Calculate relative deviation of close price from VWAP
    # Captures microstructure pressure (buying/selling at the close relative to daily average)
    vwap_pressure = (c - v) / (c + 1e-9)

    # 2. Reversal: Use 1-day return for mean-reversion
    # Reverses liquidity-driven spikes.
    reversal = -ret

    # 3. ZSCORE normalization: Ensures both components contribute meaningfully
    # Replaces rigid hardcoded weights, making the factor more adaptive to dispersion changes
    norm_pressure = ZSCORE(vwap_pressure)
    norm_reversal = ZSCORE(reversal)

    # 4. Integrate liquidity weighting: Condition the signal by 20-bar turnover
    # Dampens the signal for illiquid names where noise dominates
    liq_sqrt = np.sqrt(TS_MEAN(t, 20))

    # Combine the normalized components and weight by liquidity
    raw_signal = (norm_pressure + norm_reversal) * liq_sqrt

    # 5. Apply DECAYLINEAR smoothing: Reduces turnover and signal churn
    # 10-day lookback is a pivot between high-freq noise and medium-term persistence
    # Directly addresses the signal_turnover_ann penalty identified in lineage
    smoothed_factor = DECAYLINEAR(raw_signal, 10)

    return smoothed_factor