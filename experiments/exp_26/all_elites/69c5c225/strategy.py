from __future__ import annotations
import pandas as pd
from helper import EMA, TS_SUM, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Price-VWAP divergence: microstructure pressure metric
    # Measures if the price is trading at a premium/discount to the average cost
    div = (c - vwap) / (c + 1e-9)
    
    # 2. Abnormal volume: liquidity-based interaction (Amihud-lite substitute)
    # ZSCORE ensures outliers do not overwhelm the signal
    avg_v = TS_SUM(v, 60) / 60
    abnormal_v = ZSCORE(v / (avg_v + 1e-9))
    
    # 3. Macro regime filter: conditional weighting on USDRUB trend
    # Captures sensitivity to domestic risk regimes
    usd_trend = (usdrub / SHIFT(usdrub, 20)) - 1
    
    # Combine divergence and abnormal volume with macro-trend conditioning
    # Sign flip on divergence as it often acts as a mean-reversion signal
    raw_signal = (-div * abnormal_v) * (1 + usd_trend)
    
    # 4. Smoothing via EMA to lower signal turnover and noise
    # Span=20 provides a stable intermediate horizon
    smoothed = EMA(raw_signal, 20)
    
    # 5. Final normalization ensures stable cross-sectional ranking
    return ZSCORE(smoothed)