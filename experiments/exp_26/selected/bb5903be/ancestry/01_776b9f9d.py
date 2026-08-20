from __future__ import annotations
import pandas as pd
from helper import SHIFT, EMA, TS_STD, TS_SUM

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for vectorization
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    c_lag = SHIFT(c, 1)
    
    # 1. Slow Trend: 60-day return to capture structural price diffusion
    trend = (c / SHIFT(c, 60)) - 1
    
    # 2. Volatility-normalized Microstructure: Overnight gap relative to recent volatility
    # This ensures that gaps are meaningful relative to the stock's own historical noise
    gap = (o / c_lag) - 1
    vol_norm = TS_STD(ret, 20)
    norm_gap = gap / (vol_norm + 1e-6)
    
    # 3. Liquidity-filtering: Median ruble volume trend
    # We use volume as a proxy for conviction; higher conviction trends are more persistent
    avg_val = TS_SUM(v, 20) / 20
    liquidity_filter = v / (avg_val + 1e-6)
    
    # 4. Composite Signal: Combine slow trend and robust gap
    # The liquidity filter suppresses alpha in low-volume, noisy regimes
    raw_signal = (trend + norm_gap) * liquidity_filter
    
    # 5. Long-window smoothing: 40-day EMA reduces signal churn
    # This maintains the low-turnover mechanism that keeps turnover_reg low
    smoothed = EMA(raw_signal, span=40)
    
    # 6. Cross-sectional rank normalization provides a stable input
    # for the projection-based beta-neutral book construction
    return smoothed.rank(axis=1, pct=True).subtract(0.5)