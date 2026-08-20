from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components for microstructure-based signal generation
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Price Pressure: (Close/VWAP) identifies relative price strength versus volume-weighted average
    pressure = (c / (vwap + 1e-9)) - 1

    # 2. Volatility Scaling: (High-Low)/Close normalizes signal by intraday volatility range
    # This ensures that alpha capture is not distorted by pure noise spikes
    vol_range = (h - l) / (c + 1e-9)

    # 3. Liquidity Adjustment: Scale pressure by turnover to isolate price-driven anomalies
    # Adding a constant avoids division by zero during low-liquidity bars
    liq_adj = 1.0 / (turnover + 1e-4)
    
    # Combine components: Pressure * Liquidity Scaling / Volatility normalization
    raw_signal = pressure * liq_adj / (vol_range + 1e-3)

    # 4. Decay Smoothing: 126-day linear decay reduces annual turnover and stabilizes rankings
    # This aligns the signal with the fitness penalty and improves cost management
    smoothed = DECAYLINEAR(raw_signal, 126)

    # Return raw rank for cross-sectional comparison
    return RANK(smoothed)