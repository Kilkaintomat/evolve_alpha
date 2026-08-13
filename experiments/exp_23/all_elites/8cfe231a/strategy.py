from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, IMAX, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and macro context for the signal
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')

    # 1. Calculate relative price deviation weighted by abnormal volume
    # Using volume relative to 60-day mean to capture local liquidity shocks
    v_mean = v.rolling(60).mean()
    v_abnormal = v / (v_mean + 1e-6)
    price_dev = (c - (h + l) / 2) / ((h - l) + 1e-6)
    signal_raw = price_dev * v_abnormal

    # 2. Add IMAX-style recency signal for structural diversity
    # 30-bar lookback captures the Aroon-style trend positioning
    recency = IMAX(h, 30) / 30
    
    # 3. Combine signals and apply a long-term decay window (120 bars)
    # Longer window significantly reduces turnover and stabilizes the signal
    combined = DECAYLINEAR(signal_raw + recency, 120)

    # 4. Macro-regime conditioning using USDRUB trend (20-day)
    # Prevents signal sign-flips during range-bound FX environments
    usd_trend = usd - SHIFT(usd, 20)
    regime = (usd_trend > 0).astype(float) * 2.0 - 1.0
    
    # 5. Final cross-sectional ZSCORE to ensure independence from level-based styles
    return ZSCORE(combined * regime)