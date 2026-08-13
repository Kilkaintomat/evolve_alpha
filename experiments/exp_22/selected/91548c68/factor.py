from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_STD, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Overnight Gap Anomaly: capture idiosyncratic movement between close and open
    # This provides a source of alpha distinct from daytime momentum.
    gap = (o - c.shift(1)) / c.shift(1)

    # 2. Microstructure: Parkinson Range volatility as a liquidity friction proxy
    # More robust than simple High/Low ratios for intraday volatility estimation.
    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    
    # 3. Momentum: 30-day lookback for trend consistency
    mom = ret.rolling(30).mean()

    # 4. Volatility Normalization: scale signals by 20-bar rolling standard deviation
    # Standardizing prevents high-beta junk from dominating the cross-section.
    vol = TS_STD(ret, 20)
    scaled_mom = mom / (vol + 1e-9)
    
    # 5. Composite Alpha construction
    # Combining trend, microstructure, and overnight gap behavior.
    # Using ZSCORE for stable cross-sectional comparison across the universe.
    raw_signal = ZSCORE(scaled_mom) - ZSCORE(parkinson) + ZSCORE(gap)

    # 6. Temporal Smoothing: DECAYLINEAR to improve reactivity over static EMA
    # This reduces signal churn (improving turnover) while adapting to regime shifts.
    final_factor = DECAYLINEAR(raw_signal, 20)
    
    return final_factor