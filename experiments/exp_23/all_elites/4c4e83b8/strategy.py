from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, TS_MAX, TS_MIN, EMA, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume for microstructure and range analysis
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Price-Range Oscillator (stochastic-like relative positioning)
    # Normalizes price within a 20-day range to capture short-term mean reversion
    range_val = TS_MAX(h, 20) - TS_MIN(lo, 20)
    oscillator = (c - TS_MIN(lo, 20)) / (range_val + 1e-9)

    # 2. Parkinson Volatility normalization (High-Low range vol)
    # Robust volatility measure to dampen signals during turbulent market regimes
    parkinson_vol = (TS_MEAN((h / lo).apply(lambda x: x.apply(lambda y: 0.361 * (y**2))), 20))**0.5

    # 3. Macro-adaptive regime component: 20-day USDRUB trend
    # Modulates signal intensity based on the recent domestic currency environment
    macro_trend = TS_MEAN(DELTA(usdrub, 1), 20)

    # 4. Combine signals: oscillator, liquidity interaction, and macro tilt
    # Normalizing by Parkinson range improves signal-to-noise ratio in cross-section
    raw_signal = (oscillator * macro_trend) / (parkinson_vol + 1e-9)

    # 5. Smoothing and Cross-Sectional Ranking
    # 60-day EMA significantly reduces factor turnover to improve fitness regularizer
    smoothed = EMA(raw_signal, 60)

    # RANK ensures cross-sectional stability and market-neutrality
    return RANK(smoothed)