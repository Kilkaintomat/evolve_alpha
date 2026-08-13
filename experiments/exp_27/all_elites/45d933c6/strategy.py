from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for vectorised operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close = panel['close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Microstructure: Normalized Shadow Ratios relative to total range
    # Captures intraday buying/selling pressure via normalized wick lengths
    range_ = (high - low + 1e-9)
    upper_wick = (high - np.maximum(open_p, close)) / range_
    lower_wick = (np.minimum(open_p, close) - low) / range_
    
    # 2. Dynamic Flow: Correlation between price moves and volume intensity
    # Replaces static weight 0.1 with dynamic correlation to gauge flow conviction
    rel_vol = volume / volume.rolling(20).mean()
    price_move = close - open_p
    flow_conviction = TS_CORR(price_move, volume, 30)
    price_pressure = (np.sign(price_move) * rel_vol * flow_conviction)
    
    # 3. Alpha Construction using microstructure and flow intensity
    raw_signal = (upper_wick - lower_wick) + price_pressure
    
    # 4. Volatility Scaling: Normalized using Parkinson volatility to capture intraday dispersion
    # Parkinson vol is more stable and responsive to intraday regimes than TS_STD
    parkinson_vol = (np.log(high / low + 1e-9)**2).rolling(20).mean().pow(0.5)
    scaled_signal = raw_signal / (parkinson_vol + 1e-6)
    
    # 5. Temporal smoothing (40-bar DECAYLINEAR)
    # Optimized decay window captures persistent microstructure signal while limiting turnover
    smoothed = DECAYLINEAR(scaled_signal, 40)
    
    # 6. Final normalization for beta-neutral projection
    # Relies on ZSCORE and RANK to produce a robust cross-sectional signal
    return ZSCORE(RANK(smoothed))