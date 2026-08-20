from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    prev_c = SHIFT(c, 1)

    # 1. Microstructure: Corwin-Schultz inspired range volatility
    # This captures liquidity premium effectively compared to raw volume/price metrics
    range_vol = (np.log(h / l).clip(lower=1e-6) ** 2)
    
    # 2. Information flow: Intraday and overnight returns normalized by range
    # Decomposing return features to isolate specific microstructure regimes
    intraday_ret = (c / o) - 1
    overnight_ret = (o / prev_c) - 1
    raw_signal = (intraday_ret + overnight_ret) / (range_vol + 1e-4)

    # 3. Relative turnover: Capturing abnormal volume shocks
    # Focuses on liquidity anomalies rather than static size effects
    rel_turnover = v / (TS_MEAN(v, 20) + 1e-9)
    weighted_signal = raw_signal * rel_turnover

    # 4. Temporal smoothing (30-bar window)
    # Shortened window to reduce persistence (autocorrelation) and improve responsiveness
    smoothed = DECAYLINEAR(weighted_signal, 30)

    # 5. Cross-sectional stability
    # Final ranking for B2 projection stability
    return ZSCORE(RANK(smoothed))