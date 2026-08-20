from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MIN, DECAYLINEAR, SCALE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data to capture microstructure-backed signals
    c = panel['close'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # Calculate a price-channel reversal signal (TS_MIN/close) as our base anomaly
    # This captures the mean-reversion depth relative to recent lows
    base_reversal = TS_MIN(l, 5) / (c + 1e-12)

    # Create a liquidity-weighted volume pressure indicator
    # High volume relative to price drops suggests capitulation, increasing reversal signal strength
    vol_pressure = EMA(v, 20) / (v + 1e-12)

    # Macro-conditioning: modulate by the recent Brent trend
    # Brent is a proxy for energy-sector liquidity, a major driver of MOEX dynamics
    brent_trend = (brent - brent.shift(10)) / (brent.shift(10) + 1e-12)
    macro_signal = base_reversal * vol_pressure * brent_trend

    # Apply smooth linear decay to enforce signal persistence
    # A 20-bar decay window stabilizes the turnover profile compared to the raw signal
    smoothed_signal = DECAYLINEAR(macro_signal, 20)

    # Cross-sectional scaling ensures rank stability across the 50-name universe
    # This prevents extreme outliers from driving unnecessary turnover in the long-only book
    return SCALE(smoothed_signal)