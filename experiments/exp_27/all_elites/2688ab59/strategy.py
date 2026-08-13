from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive features into wide matrices for vector operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close = panel['close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Price Pressure: Intraday trend normalized by the daily price range
    # Using (high-low) as a divisor provides a local volatility scale per bar
    price_pressure = (close - open_p) / (high - low + 1e-12)

    # 2. Abnormal Volume: Identify liquidity-driven anomalies using a median filter
    # Median filter is more robust than mean to volume spikes and outliers
    vol_med60 = volume.rolling(60).median()
    abnormal_vol = volume / (vol_med60 + 1e-9)

    # 3. VWAP Deviation: Institutional execution slippage benchmark
    # Captures if the closing price deviates from the daily volume-weighted average
    vwap_dev = (close / vwap - 1)

    # 4. Parkinson Volatility: Robust microstructure noise measurement
    # Uses the high/low range to estimate true price dispersion
    log_range = (np.log(high / low)**2) / (4 * np.log(2))
    # Longer rolling window (60) makes the volatility denominator more regime-stable
    vol_adj = log_range.rolling(60).median().pow(0.5) + 1e-9

    # 5. Composite Signal: Combine pressure, volume, and VWAP deviation
    # Modulate by abnormal volume to focus on significant liquidity moves
    raw_signal = (price_pressure * abnormal_vol + vwap_dev) / vol_adj

    # 6. Temporal smoothing: EMA(60) reduces turnover compared to previous EMA(35)
    # A 60-bar span balances responsiveness to alpha with the turnover regularizer constraint
    smoothed = EMA(raw_signal, span=60)

    # Final cross-sectional ranking enables beta-neutral projection
    # RANK ensures stability and Gaussian-like output distribution
    return ZSCORE(RANK(smoothed))