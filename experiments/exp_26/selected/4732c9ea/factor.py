from __future__ import annotations
import pandas as pd
from helper import EMA, TS_SUM, ZSCORE, SHIFT, RANK, RSQUARE_T, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core features for vector-based calculation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Overnight Gap: capture microstructure information separate from trend momentum
    gap = (o / SHIFT(c, 1)) - 1
    
    # 2. Intraday Pressure: divergence between close and VWAP
    intraday = (c / (vwap + 1e-12)) - 1
    
    # 3. Abnormal Volume: normalized liquidity intensity using 60-day mean for stability
    avg_vol = TS_SUM(v, 60) / 60
    abnormal_vol = v / (avg_vol + 1e-12)
    
    # 4. Composite signal combining gap and intraday pressure
    raw_alpha = (gap * 0.6 + intraday * 0.4) * abnormal_vol
    
    # 5. Path Quality Filter: Weight signals by trend R-squared to favor conviction
    trend_strength = RSQUARE_T(c, 60)
    filtered_alpha = raw_alpha * trend_strength
    
    # 6. Apply longer EMA smoothing to reduce signal churn and turnover
    smoothed = EMA(filtered_alpha, 60)
    
    # 7. Volatility-normalized dampening to stabilize signal against transient regimes
    # Dividing by TS_STD provides a more robust Z-score based approach
    signal_vol = TS_STD(smoothed, 60)
    z_signal = smoothed / (signal_vol + 1e-12)
    
    # Final cross-sectional rank for beta-neutral book construction
    return z_signal.rank(axis=1, pct=True).subtract(0.5)