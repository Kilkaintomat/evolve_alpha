from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data: High, Low, Volume, USDRUB context
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (high/low range)
    # Captures liquidity frictions; higher range relative to volume indicates costlier execution
    spread = (h - l) / (v + 1e-9)
    
    # 2. Macro-conditioning: Integrate USDRUB 60-day momentum
    # Scales the liquidity spread by macro sensitivity to reduce idiosyncratic noise
    usdrub_trend = (usdrub - usdrub.shift(60)) / (usdrub.rolling(60).std() + 1e-9)
    
    # 3. Combine signals and normalize by 20-day volatility
    # Normalize by cross-sectional volatility for a stable ranking
    vol_adj = TS_STD(spread, 20)
    raw_signal = (spread * (1.0 + 0.2 * usdrub_trend)) / (vol_adj + 1e-9)

    # 4. Long-Horizon Smoothing: Target annual turnover < 10
    # EMA(120) significantly reduces churn compared to shorter-term signals
    ranked = RANK(raw_signal)
    return EMA(ranked, 120)