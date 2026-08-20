from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price components for microstructure analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    prev_close = panel['adj_close'].unstack('secid').shift(1)
    
    # 1. Microstructure components: Intraday pressure and overnight gaps
    # Intraday: Close vs VWAP deviation, Overnight: Open vs Previous Close
    intra_pressure = (close / vwap) - 1
    overnight_gap = (open_p / prev_close) - 1
    
    # 2. Risk regime filter: Parkinson volatility
    # Parkinson range provides a more stable estimate of intraday volatility than high-frequency returns
    range_log = np.log((high / low).clip(lower=1e-6))
    parkinson_vol = 0.5 * (range_log**2)
    # Smoothed volatility proxy to form a regime filter
    vol_regime = EMA(parkinson_vol, 20)
    
    # 3. Combined alpha signal calculation
    # We weight the microstructure components inversely by recent vol regime
    # This prevents the signal from taking large bets in high-volatility/low-conviction regimes
    # Adding a small constant to vol_regime for numerical stability
    combined_alpha = (intra_pressure + overnight_gap) / (vol_regime + 0.01)
    
    # 4. Smoothing to control signal turnover
    # Using 30-bar EMA provides a balance between predictive persistence and signal speed
    smoothed_alpha = EMA(combined_alpha, 30)
    
    # 5. Cross-sectional normalization
    # Using ZSCORE(RANK()) provides robust output for beta-neutral projection
    return ZSCORE(RANK(smoothed_alpha))