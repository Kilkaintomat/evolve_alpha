from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and macro context for the mechanism
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # Calculate microstructure anomaly: price deviation from VWAP
    # This captures short-term liquidity-driven price displacement
    vwap_pressure = (c / v) - 1.0

    # Calculate regime-aware multiplier using USDRUB trend (60-day lookback)
    # This filters the anomaly based on the macro FX volatility regime
    fx_trend = (fx - SHIFT(fx, 60)) / SHIFT(fx, 60)
    
    # Apply regime-filtered factor calculation
    # The trend interaction helps isolate alpha in macro-sensitive regimes
    raw_signal = vwap_pressure * fx_trend

    # Use EMA to smooth the signal and reduce churn (turnover reduction)
    # A 60-day window target focuses on persistent liquidity anomalies
    smoothed_factor = EMA(raw_signal, 60)

    # Normalize across the cross-section per bar to ensure stable rank output
    # ZSCORE prevents extreme outliers from dominating the selection pool
    return ZSCORE(smoothed_factor)