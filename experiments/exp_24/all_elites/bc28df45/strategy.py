from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, CORR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs for microstructure and liquidity analysis
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # Execution pressure: measure how price closes relative to its VWAP.
    # This signals institutional participation/pressure that momentum signals miss.
    exec_pressure = (c - vwap) / (c + 1e-9)
    
    # Calculate intraday Parkinson-style range intensity to scale for regime volatility.
    # More robust than close-to-close std since it uses high/low daily volatility.
    range_vol = np.log(h / (lo + 1e-9)).rolling(20).std()
    
    # Liquidity-weighted impact bias: Inverse of the price impact (Value/Volume).
    # This penalizes high-impact names that cause execution-side book slippage.
    impact_bias = 1.0 / ((val / (v + 1e-9)) + 1e-4)
    
    # Combine the microstructure signals.
    # We multiply by impact_bias to prioritize high-liquidity, low-impact names.
    raw_signal = exec_pressure * impact_bias / (range_vol + 1e-9)
    
    # Apply heavy EMA smoothing (window=60) to align with longer decay horizon expectations
    # and reduce signal jitter/turnover.
    smoothed_signal = EMA(raw_signal, 60)
    
    # Final cross-sectional ranking.
    # Using rank-based output ensures the book is always top-heavy without needing extra thresholds.
    return RANK(smoothed_signal)