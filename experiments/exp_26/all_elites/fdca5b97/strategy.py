from __future__ import annotations
import pandas as pd
from helper import EMA, TS_SUM, ZSCORE, SHIFT, RANK, RSQUARE_T, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core features for vectorized processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: Overnight gap and intraday pressure
    # Captured as independent sources of short-term alpha
    gap = (o / SHIFT(c, 1)) - 1
    intraday = (c / (vwap + 1e-12)) - 1
    
    # 2. Abnormal Volume: Normalized liquidity intensity
    # Helps filter price movements that lack significant volume support
    avg_vol = TS_SUM(v, 20) / 20
    abnormal_vol = v / (avg_vol + 1e-12)
    
    # 3. Path Quality: R-squared of 60-day price trend
    # Filters for stocks with high-conviction, stable trends
    trend_quality = RSQUARE_T(c, 60)
    
    # 4. Composite signal with trend quality filter
    raw_alpha = (gap * 0.6 + intraday * 0.4) * abnormal_vol * trend_quality
    
    # 5. Long-window smoothing to meet <10x turnover target
    # Span increased to 60 to force slower signal evolution
    smoothed = EMA(raw_alpha, 60)
    
    # 6. Rank-change penalty
    # Normalized by volatility to stabilize the signal against market noise
    z_signal = ZSCORE(smoothed)
    rank_signal = RANK(z_signal)
    vol_norm = TS_STD(z_signal, 20) + 1e-12
    penalty = RANK(z_signal - SHIFT(z_signal, 1)) / vol_norm
    
    # Final signal constrained by cross-sectional rank stability
    # Increased penalty weight to 0.7 to enforce lower churn
    return z_signal - 0.7 * penalty