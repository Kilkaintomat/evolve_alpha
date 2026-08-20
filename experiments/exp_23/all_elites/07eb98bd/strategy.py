from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price components for signal construction
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    prev_c = c.shift(1)
    
    # 1. Overnight Gap: Identify overnight alpha vs intraday drift
    # Captured as log return from yesterday close to today open
    gap = np.log(o / prev_c)
    
    # 2. Corwin-Schultz spread proxy: Better liquidity friction estimate than Parkinson
    # High-Low ratio variance captures bid-ask spread and microstructure noise
    hl_ratio = np.log(h / l)**2
    spread_proxy = TS_MEAN(hl_ratio, 20)
    
    # 3. Microstructure Momentum: 10-day trend scaled by liquidity friction
    # Using shorter EMA (10) to address current high autocorrelation issues
    momentum = (c / c.shift(10)) - 1.0
    signal = (momentum - gap) / (spread_proxy + 1e-6)
    
    # 4. Agility: Fast smoothing to reduce rank autocorrelation
    # EMA window reduced to 5 to force faster adaptation
    fast_signal = EMA(signal, 5)
    
    # 5. Volatility Cap: Clamp signal output by 5-day realized volatility
    # Normalized reduction of signal exposure during high-noise regimes
    vol_5d = c.pct_change().rolling(5).std()
    final_factor = fast_signal / (vol_5d + 1e-6)
    
    # 6. Rank for cross-sectional stability in long-only book
    return RANK(final_factor)