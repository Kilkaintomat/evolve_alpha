from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_STD, DECAYLINEAR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel series: price and volume data
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Microstructure signal: Corwin-Schultz spread proxy
    # Captured via log range squared; a proxy for daily liquidity friction.
    # Using 2-day smoothing for better responsiveness vs noise
    range_sq = (np.log(h / lo))**2
    h_lo_2 = (np.log(h.shift(1) / lo.shift(1)))**2
    spread = EMA(range_sq, 2) + EMA(h_lo_2, 2)
    
    # 2. VWAP-Relative Pressure: Close vs VWAP
    # Identifies intraday exhaustion/pressure; a standard alpha component.
    vwap_pressure = c / vwap - 1.0
    
    # 3. Combine microstructure and relative price pressure
    # Using rank to ensure cross-sectional robustness and limit outlier effects.
    # Inverse spread rank (higher spread = lower liquidity = lower quality anomaly).
    signal = RANK(vwap_pressure) * (1.0 - RANK(spread))
    
    # 4. Volatility Scaling
    # Normalize by 60-day return volatility to ensure signal stability in high-vol regimes.
    vol = TS_STD(c.pct_change(fill_method=None), 60)
    scaled_signal = signal / (vol + 1e-9)
    
    # 5. Decay and final ranking
    # Apply 40-bar linear decay to smooth turnover and align with information decay horizon.
    return DECAYLINEAR(scaled_signal, 40)