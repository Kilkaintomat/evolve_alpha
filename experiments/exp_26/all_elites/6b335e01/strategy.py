from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components for microstructure analysis
    # c: close price, v: volume, val: ruble turnover, vwap: vwap
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. VWAP Pressure: Close vs VWAP relative to price
    # This measures intraday mean reversion pressure at closing
    vwap_pressure = (c - vwap) / (c + 1e-9)
    
    # 2. Liquidity weight: Turnover ratio (volume / shares outstanding)
    # We use this to scale signal confidence based on market participation
    turnover = val / (TS_MEAN(val, 20) + 1e-9)
    
    # 3. Combine pressure and liquidity with EMA to force persistence
    # EMA with 10-day window reduces signal noise and improves autocorr
    signal = EMA(vwap_pressure * RANK(turnover), 10)
    
    # 4. Final rank to normalize cross-sectionally for beta-neutral book stability
    # This ensures consistent tail-behavior which is required for B2 performance
    return RANK(signal)