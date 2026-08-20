from __future__ import annotations
import pandas as pd
from helper import TS_CORR, LOG, SHIFT, ZSCORE, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting core price/volume data
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # 1. Price dynamics: 60-day return ratio
    pr = c / SHIFT(c, 1)
    
    # 2. Liquidity dynamics: Z-scored relative volume vs 60d mean
    # This replaces log-volume to ensure cross-sectional comparability
    avg_v = TS_MEAN(v, 60)
    vr = ZSCORE(v / (avg_v + 1e-9))
    
    # 3. Microstructure interaction: 60-day correlation of price and volume
    # Window increased to 60 to slow down signal and reduce turnover
    raw_signal = TS_CORR(pr, vr, 60)
    
    # 4. Final smoothing: DECAYLINEAR to prioritize recent information 
    # while ensuring stability over time
    smoothed = DECAYLINEAR(raw_signal, 20)
    
    # 5. Normalize across cross-section for beta-neutral robustness
    return smoothed.rank(axis=1, pct=True).subtract(0.5)