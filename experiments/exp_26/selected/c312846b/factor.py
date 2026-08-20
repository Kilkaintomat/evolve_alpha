from __future__ import annotations
import pandas as pd
from helper import EMA, TS_SUM, ZSCORE, SHIFT, RANK, RSQUARE_T, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Overnight Gap: microstructure information distinct from intraday
    gap = (o / SHIFT(c, 1)) - 1
    
    # 2. Intraday Pressure: close vs VWAP divergence
    intraday = (c / (vwap + 1e-12)) - 1
    
    # 3. Abnormal Volume: liquidity intensity normalization
    avg_vol = EMA(v, 20)
    abnormal_vol = v / (avg_vol + 1e-12)
    
    # 4. Composite signal with path-quality filter
    # Multiplying by R-squared filters for high-conviction trends
    trend_stability = RSQUARE_T(c, 60)
    raw_alpha = (gap * 0.6 + intraday * 0.4) * abnormal_vol * trend_stability
    
    # 5. Smoothing with longer span to reduce turnover penalty
    smoothed = EMA(raw_alpha, 40)
    z_signal = ZSCORE(smoothed)
    
    # 6. Rank-change penalty: stronger penalty (0.6) forces sign stability
    # Normalized by rolling volatility to ensure scaling consistency
    signal_diff = z_signal - SHIFT(z_signal, 1)
    penalty = RANK(signal_diff / (TS_STD(z_signal, 20) + 1e-12))
    
    # Return the penalized ranking for beta-neutral construction
    final_signal = z_signal - 0.6 * penalty
    return final_signal