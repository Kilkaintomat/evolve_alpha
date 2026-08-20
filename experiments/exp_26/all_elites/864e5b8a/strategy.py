from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, TS_STD, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for vectorized cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    c_prev = c.shift(1)
    
    # 1. Price Decomposition
    # Overnight gap captures micro-structure; intraday captures trend
    gap = np.log(o / c_prev)
    intraday = np.log(c / o)
    
    # 2. Multi-window trend intensity calculation
    # Combining short and medium windows to detect trend persistence
    trend_20 = EMA(intraday, 20)
    trend_60 = EMA(intraday, 60)
    trend_combined = 0.4 * trend_20 + 0.6 * trend_60
    
    # 3. Microstructure Conviction: volume-price correlation ensemble
    # Using ZSCORE for each component to maintain stable magnitude before cross-multiplication
    conviction_20 = CORR(intraday, v, 20)
    conviction_60 = CORR(intraday, v, 60)
    conviction = 0.5 * ZSCORE(conviction_20) + 0.5 * ZSCORE(conviction_60)
    
    # 4. Overnight Gap Reversal Logic
    # Sign-flip the gap signal if it is an outlier relative to 60-day volatility
    gap_vol = TS_STD(gap, 60)
    gap_signal = ZSCORE(gap) * np.where(gap.abs() > gap_vol, -1.0, 1.0)
    
    # 5. Composite Alpha Construction
    # Combining trend and microstructure conviction with ZSCORE normalization
    # This prevents any single component from dominating the signal
    raw_alpha = (ZSCORE(trend_combined) + gap_signal) * conviction
    
    # 6. Smoothing to enforce persistence
    # Using EMA (40) to force persistence and reduce rank churn
    smoothed_alpha = EMA(raw_alpha, 40)
    
    # 7. Final cross-sectional normalization
    # Standardize result to ensure robust ranking for beta-neutral book construction
    return ZSCORE(smoothed_alpha)