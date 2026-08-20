from __future__ import annotations
import pandas as pd
from helper import IMAX, IMIN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary inputs from panel
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Base mechanism: Aroon-style range oscillator (normalized to 30 days)
    range_factor = (IMAX(h, 30) - IMIN(lo, 30)) / 30
    
    # 2. Intraday price pressure indicator: (close - vwap) / vwap
    # Signals intraday mean-reversion pressure which is useful for short-term alpha
    pressure = (c - v) / v
    
    # 3. Liquidity-based scaling using volume
    # Normalize volume to 60-day average to identify abnormal volume spikes
    # This helps in reducing the influence of illiquid/noisy names
    liquidity = vol / EMA(vol, 60)
    
    # Combine the range factor with microstructure signal and liquidity adjustment
    # The pressure signal adds a non-linear component to the range oscillator
    combined = (range_factor + pressure) * liquidity
    
    # 4. Smoothing to reduce high turnover penalty
    # EMA with 5 period window reduces noise in the signal and prevents excessive churn
    return EMA(combined, 5)