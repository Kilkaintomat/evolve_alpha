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
    
    # 1. Microstructure: Normalized Shadow Ratios
    # Captures intraday buying/selling pressure via wick lengths relative to the total range
    range_ = (high - low + 1e-9)
    upper_wick = (high - np.maximum(open_p, close)) / range_
    lower_wick = (np.minimum(open_p, close) - low) / range_
    wick_signal = upper_wick - lower_wick
    
    # 2. Dynamic Flow Intensity
    # Use relative volume log-transformed to dampen extreme spikes
    rel_vol = np.log(1 + (volume / volume.rolling(20).mean()))
    # Dynamic scaling using rolling correlation of price action and volume 
    # to isolate institutional liquidity rather than noise
    price_action = close - open_p
    intensity = TS_CORR(price_action, volume, 20)
    price_pressure = np.sign(price_action) * rel_vol * intensity
    
    # 3. Volatility Normalization (Parkinson range)
    # Provide robust volatility scaling to filter out high-volatility junk
    parkinson_vol = (np.log(high / (low + 1e-9) + 1e-9)**2) / (4 * np.log(2))
    vol_norm = parkinson_vol.rolling(60).mean().pow(0.5) + 1e-6
    
    # 4. Composite Signal Construction
    # Combine microstructure and volume-price interactions, scaled by range-vol
    raw_signal = (wick_signal + price_pressure) / vol_norm
    
    # 5. Temporal smoothing (30-bar DECAYLINEAR for improved responsiveness)
    # Reduces turnover while keeping signal fresh for beta-neutral projection
    smoothed = DECAYLINEAR(raw_signal, 30)
    
    # 6. Cross-sectional ranking to ensure standard normal distribution
    # required for the B2 book mechanics
    return ZSCORE(RANK(smoothed))