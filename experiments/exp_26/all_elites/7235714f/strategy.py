from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for vectorized operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Overnight Gap (Close to Open) for information diffusion
    # Log return of opening drift captures news-driven structural breaks
    gap = np.log(o / (c_prev + 1e-9))

    # 2. Intraday VWAP Divergence (Open to Close) for microstructure pressure
    # Measures institutional execution slippage relative to fair value
    vwap_pressure = (c - vw) / (c + 1e-9)

    # 3. Macro Regime Filter (USDRUB 20-day trend)
    # Normalizes signal strength based on FX market environment
    usd_trend = (usd / usd.shift(20) - 1.0)
    regime_filter = np.sign(usd_trend)

    # 4. Volatility Scaling using Parkinson Range
    # Parkinson range is more stable than simple std-dev across regimes
    log_range = np.log(h / (l + 1e-9))
    vol_norm = (log_range**2).rolling(60).mean().pow(0.5)

    # 5. Signal Synthesis
    # Combined components normalized by Parkinson range and filtered by regime
    raw_signal = (gap + vwap_pressure) / (vol_norm + 1e-9) * regime_filter

    # 6. Smoothing and Stationarity
    # DECAYLINEAR (60) reduces signal noise and rank autocorrelation
    smoothed = DECAYLINEAR(raw_signal.replace([np.inf, -np.inf], np.nan), 60)

    # Final cross-sectional RANK ensures stationarity for B2 projection
    return RANK(smoothed)