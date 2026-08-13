from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, CORR, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    close = panel['close'].unstack('secid')
    prev_close = close.shift(1)
    open_p = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Overnight Gap: capture microstructure frictions at market open
    gap = (open_p / prev_close) - 1
    
    # 2. Intraday Pressure: Price-VWAP divergence
    # Measures institutional liquidity demand throughout the session
    pressure = (close / vwap) - 1
    
    # 3. Non-linear interaction: Pressure scaled by directional gap sign
    # Captures regime-specific mean-reversion tendencies
    alpha_base = pressure * np.sign(gap)
    
    # 4. Volatility Normalization: Rank-based Parkinson scaling
    # Robust measure of intraday dispersion normalized to maintain cross-sectional bounds
    log_range = (np.log(high / low)**2) / (4 * np.log(2))
    vol = log_range.rolling(20).mean().pow(0.5)
    vol_norm = RANK(vol)
    
    # 5. Combined Signal with Liquidity Filtering
    # Use volume-price correlation to identify sustainable flow regimes
    ret = close.pct_change()
    flow = CORR(ret, volume, 20)
    raw_signal = (alpha_base + flow) / (vol_norm + 1e-6)
    
    # 6. Smoothing to reduce turnover regularizer penalty
    # 63-bar DECAYLINEAR aligns with a quarter-year institutional window
    smoothed = DECAYLINEAR(raw_signal, 63)
    
    # 7. Final ranking ensures stability for Beta-Neutral projection
    return ZSCORE(RANK(smoothed))