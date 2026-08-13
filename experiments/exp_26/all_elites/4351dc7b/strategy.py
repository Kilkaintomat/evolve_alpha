from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, TS_SUM, ZSCORE, SHIFT, RANK, RSQUARE_T, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Overnight Gap: microstructure information distinct from intraday
    # Normalize gap by trailing volatility to handle different volatility regimes
    gap = (o / SHIFT(c, 1)) - 1
    gap_norm = gap / (TS_STD(gap, 20) + 1e-12)
    
    # 2. Intraday Pressure: close vs VWAP divergence
    intraday = (c / (vwap + 1e-12)) - 1
    
    # 3. Abnormal Volume: liquidity intensity normalization
    # Use EMA to identify structural volume shifts
    abnormal_vol = v / (EMA(v, 20) + 1e-12)
    
    # 4. Composite signal with sigmoid-transformed path-quality filter
    # Sigmoid function (1 / (1 + exp(-x))) sharpens R-squared focus
    r2 = RSQUARE_T(c, 60)
    trend_stability = 1 / (1 + np.exp(-10 * (r2 - 0.5)))
    raw_alpha = (gap_norm * 0.5 + intraday * 0.5) * abnormal_vol * trend_stability
    
    # 5. Smoothing with longer span to reduce turnover penalty
    # Increased span to 60 to prioritize persistence
    smoothed = EMA(raw_alpha, 60)
    z_signal = ZSCORE(smoothed)
    
    # 6. Exponentially decaying rank-change penalty
    # Prevents signal churn by penalizing sudden rank shifts
    signal_diff = z_signal - SHIFT(z_signal, 1)
    penalty = RANK(signal_diff / (TS_STD(z_signal, 20) + 1e-12))
    decaying_penalty = EMA(penalty, 20)
    
    # Return the penalized ranking for beta-neutral construction
    # Final signal balances alpha strength with stability
    final_signal = z_signal - 0.4 * decaying_penalty
    return final_signal