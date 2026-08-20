from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume data for microstructure analysis
    # Using unstack to align data in (begin, secid) grid
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    prev_c = c.shift(1)

    # Abnormal Turnover: Measure liquidity shocks relative to 60-day baseline
    # High turnover relative to mean suggests institutional activity
    avg_v = TS_MEAN(v, 60)
    abnormal_vol = v / avg_v.replace(0, 1.0)
    
    # Overnight Gap: (Open / Close_t-1) - 1
    # Captures immediate microstructure reversal potential at market open
    gap = (o / prev_c) - 1.0
    
    # Combine abnormal volume with gap-based reversal
    # Sign flip for gap because opening spikes typically revert
    raw_signal = -1.0 * gap * ZSCORE(abnormal_vol)
    
    # Smooth with DECAYLINEAR to suppress noise and control turnover
    # 20-bar window provides persistence without excessive lag
    smoothed_signal = DECAYLINEAR(raw_signal, 20)
    
    # Final cross-sectional ZSCORE to ensure ranking stability
    return ZSCORE(smoothed_signal)