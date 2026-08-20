from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    # Using open, low, vwap, and volume to incorporate price-volume interplay
    o = panel['open'].unstack('secid')
    l = panel['low'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Price Pressure: Intraday reversal logic centered on VWAP
    # Measures the gap between open and VWAP pressure, smoothed to reduce noise
    pressure = (o - vw) / (l + 1e-9)
    
    # 2. Liquidity Scaling: Normalizing by volume to emphasize institutional signals
    # Using volume to dampen noise in low-liquidity spikes
    liquidity_vol = vol.rolling(60).mean()
    scaled_pressure = pressure / (liquidity_vol + 1e-9)

    # 3. Temporal Smoothing: Apply 60-bar DECAYLINEAR to drastically reduce turnover
    # This forces the signal to capture persistent structure rather than high-frequency noise
    smoothed_pressure = DECAYLINEAR(scaled_pressure, 60)

    # 4. Momentum Interaction: Combining price drift with volume-weighted pressure
    # Using delta to capture the rate of change in VWAP to identify trend reversals
    price_momentum = DELTA(vw, 20)
    raw_signal = smoothed_pressure + ZSCORE(price_momentum)

    # 5. Final cross-sectional ranking
    # ZSCORE of the composite provides a robust, continuous signal for the beta-neutral book
    return ZSCORE(raw_signal)