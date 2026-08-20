from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Map raw primitives; using unstack for efficient cross-sectional calculation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Price Pressure: Combine intraday VWAP deviation and overnight gap info
    # Overnight gap captures discontinuous information, reducing intraday VWAP bias
    intraday_pressure = (c / vwap) - 1
    overnight_gap = (c / o.shift(1)) - 1
    # Non-linear amplification via SIGNEDPOWER during high-vol volatility regimes
    pressure = SIGNEDPOWER(intraday_pressure + 0.5 * overnight_gap, 1.5)

    # 2. Volatility Normalization: Parkinson range with 60-bar lookback for regime stability
    # Parkinson range is more robust to intraday noise than simple standard deviations
    vol_norm = (high / low).rolling(60, min_periods=20).mean()

    # 3. Liquidity Anomaly: Scaled turnover proxy captures intensity of liquidity traps
    liq_risk = turnover / (vol_norm + 1e-9)

    # 4. Integrate components: Signal scales with pressure, moderated by liquidity risk
    raw_signal = pressure * (1.0 / (liq_risk + 1e-9))

    # 5. Smoothing & Ranking: Reduce churn to hit 10x target with 126-day decay
    # 126-bar decay is a sweet spot for maintaining recency while lowering annual turnover
    smoothed_signal = DECAYLINEAR(raw_signal, 126)

    # Return final cross-sectional rank for stable long-only book construction
    return RANK(smoothed_signal)