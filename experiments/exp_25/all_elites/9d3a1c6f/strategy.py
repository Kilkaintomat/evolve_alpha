from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_STD, CORR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for cross-sectional analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap with range vol suppression
    range_vol = (high - low) / (close + 1e-9)
    gap = (open_p - close.shift(1)) / (close.shift(1) + 1e-9)
    # Normalize by Parkinson-like volatility to reduce signal noise
    gap_signal = gap / (range_vol + 1e-9)

    # 2. Microstructure: Price-VWAP divergence (liquidity pressure)
    # Normalized to maintain cross-sectional consistency
    vwap_div = (close - vwap) / (vwap + 1e-9)

    # 3. Liquidity regime filter: turnover ratio relative to 60-day trend
    # Filters out low-liquidity noise to improve IC stability
    adv60 = TS_MEAN(volume, 60)
    liq_filter = volume / (adv60 + 1e-9)

    # 4. Persistence: Z-scored FX trend interaction
    # Capturing currency regime shifts to bias momentum signals
    fx_trend = (usdrub - usdrub.shift(60)) / (TS_STD(usdrub, 60) + 1e-9)

    # 5. Combined alpha with non-linear liquidity interaction
    # Multiplicative interaction aligns liquidity exhaustion with persistent FX regimes
    raw_alpha = (ZSCORE(gap_signal) + ZSCORE(vwap_div)) * liq_filter * (1.0 + fx_trend)

    # 6. Extended smoothing window (90 bars) to reduce turnover
    # Reduces churn and aligns with low-churn fitness requirements
    smoothed_alpha = DECAYLINEAR(raw_alpha, 90)

    # 7. Final cross-sectional ranking
    # Standardizing across the liquid universe for the long-only book harness
    return RANK(smoothed_alpha)