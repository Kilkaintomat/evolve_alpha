from __future__ import annotations
import pandas as pd
from helper import SHIFT, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core features for vectorization
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c_lag = SHIFT(c, 1)
    
    # Macro context: Brent oil trend provides a regime-sensitive anchor
    brent = panel['brent'].unstack('secid')
    brent_trend = (brent / SHIFT(brent, 20)) - 1
    
    # 1. Slow Trend: 60-day return to capture structural price diffusion
    trend = (c / SHIFT(c, 60)) - 1
    
    # 2. Volatility-normalized Microstructure: Overnight gap relative to Parkinson range
    # Parkinson range provides a proxy for intraday noise (volatility)
    parkinson_vol = (h / l).rolling(20).apply(lambda x: (x**2).mean()**0.5)
    gap = (o / c_lag) - 1
    norm_gap = gap / (parkinson_vol + 1e-6)
    
    # 3. Composite Signal: Combine trend, gap, and macro regime conditioning
    # Incorporating macro trend as a non-linear multiplier to the core signal
    raw_signal = (trend + norm_gap) * (1 + brent_trend)
    
    # 4. Smoothing: EMA window 40 reduces turnover cost
    # Balancing signal decay with turnover reduction
    smoothed = EMA(raw_signal, span=40)
    
    # 5. Return cross-sectional rank for beta-neutral book construction
    # Rank-normalization ensures a consistent signal for the projection engine
    return smoothed.rank(axis=1, pct=True).subtract(0.5)