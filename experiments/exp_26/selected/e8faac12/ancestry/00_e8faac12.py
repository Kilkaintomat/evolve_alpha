from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, SIGNEDPOWER, TS_SUM, SHIFT

def get_parkinson_vol(high, low, window=22):
    # Calculate Parkinson volatility to estimate intraday range-based risk
    log_range = (np.log(high) - np.log(low)) ** 2
    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core market primitives
    close = panel['close'].unstack('secid')
    close_lag = SHIFT(close, 1)
    open_px = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Overnight Gap: Information diffusion proxy
    gap = (open_px / (close_lag + 1e-9)) - 1.0
    
    # 2. VWAP Pressure: Intraday mean reversion signal
    pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 3. Multi-scale Liquidity Normalization
    # Blend short-term (10) and medium-term (60) liquidity to capture regime shifts
    liq_short = vol / (TS_MEAN(vol, 10) + 1e-9)
    liq_long = vol / (TS_MEAN(vol, 60) + 1e-9)
    liq_norm = (liq_short + liq_long) / 2.0

    # 4. Parkinson Volatility Dampener
    # Use 22-day window to remain responsive to recent regime shifts
    p_vol = get_parkinson_vol(high, low, 22)
    vol_dampener = 1.0 / (p_vol + 1e-9)

    # 5. Non-linear Composite Signal Synthesis
    # Use SIGNEDPOWER to amplify tail conviction and reduce noise in low-vol regimes
    raw_signal = SIGNEDPOWER(gap * 0.6 + pressure * 0.4, 0.5) * liq_norm * vol_dampener
    
    # 6. Adaptive Smoothing: 20-day EMA to balance responsiveness and signal turnover
    smoothed = EMA(raw_signal, 20)

    # Return RANK to enforce cross-sectional stationarity
    return RANK(smoothed)