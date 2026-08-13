from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs for microstructure and macro-context
    c = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure: Normalized execution pressure relative to VWAP.
    # This captures institutional flow pressure that persists beyond the daily close.
    exec_pressure = (c - vwap) / (c + 1e-9)
    
    # 2. Volatility Scaling: Use Parkinson-like range to adjust for regimes.
    # This penalizes high-volatility, lower-predictability names, improving Martin ratio.
    range_vol = (np.log(h / (l + 1e-9))).rolling(20).std()
    
    # 3. Macro Conditioning: Incorporate USDRUB trend as a regime factor.
    # We use the relative strength of the FX trend as a multiplier for the alpha.
    fx_trend = (usdrub / usdrub.shift(10) - 1.0)
    
    # 4. Integrate signal: Apply trend to pressure and smooth for turnover reduction.
    # Using a 60-day EMA reduces high-frequency noise and lowers total gross turnover.
    raw_signal = exec_pressure * fx_trend / (range_vol + 1e-9)
    smoothed_signal = EMA(raw_signal, 60)
    
    # Final cross-sectional rank for long-only book stability.
    return RANK(smoothed_signal)