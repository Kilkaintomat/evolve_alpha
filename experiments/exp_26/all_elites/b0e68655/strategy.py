from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide panels for efficient cross-sectional calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure pressure: Intraday mean reversion signal (Close vs VWAP deviation)
    pressure = (close - vwap) / (close + 1e-9)

    # 2. Liquidity proxy: Amihud-lite (absolute return divided by volume) to gate pressure signals
    # This filters out noise from illiquid moves that are prone to extreme price impact
    amihud = (ret.abs() / (volume + 1e-9)).rolling(60).median()
    liquidity_gate = 1.0 / (1.0 + amihud.clip(0, 1e-4) * 1e4)

    # 3. Macro Regime Gating: Adaptive multiplier based on recent currency trend
    # Scaling the raw alpha by the 20-day trend of USDRUB
    macro_trend = (usdrub / usdrub.shift(20) - 1.0)
    regime_multiplier = 1.0 + macro_trend.rolling(60).mean() # Smoothing macro signal

    # 4. Overnight information flow: (Open_t / Close_t-1) - 1
    gap = (open_p / SHIFT(close, 1)) - 1

    # 5. Composite logic: Combining gap and liquidity-gated pressure
    # Smoothing with 60-day EMA to satisfy turnover constraints and reduce rank churning
    raw_signal = (gap * EMA(volume, 60)) - (pressure * liquidity_gate)
    
    # 6. Final signal construction: Applying EMA smoothing to force persistence
    # ZSCORE normalization applied once at the end to maximize informativeness of the output
    smoothed_signal = EMA(raw_signal, 60) * regime_multiplier

    return ZSCORE(smoothed_signal)