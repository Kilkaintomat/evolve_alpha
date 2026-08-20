from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_STD, ZSCORE, CORR, DECAYLINEAR, SHIFT, RANK, SLOPE_T, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core data for signal construction
    r = panel['ret'].unstack('secid')
    v = panel['volume'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    
    # 1. Microstructure: Liquidity-adjusted price pressure (Amihud-like)
    # Normalizing return impact by volume helps identify microstructure inefficiencies
    price_pressure = ((vwap / (c + 1e-9)) - 1.0) / (v / TS_MEAN(v, 60) + 1e-9)
    
    # 2. Intraday Gap: Capture overnight information shocks
    # Normalized by volatility to ensure signal weight consistency
    gap = (o / SHIFT(c, 1)) - 1.0
    gap_n = gap / (TS_STD(r, 60) + 1e-9)
    
    # 3. Macro Regime Filter: Brent trend
    # Using SLOPE_T to capture local directional movement
    brent_trend = np.sign(SLOPE_T(brent, 20))
    
    # 4. Composite signal creation
    # Interaction between microstructure noise and macro trends creates a diverse signal
    raw_signal = (ZSCORE(price_pressure) + ZSCORE(gap_n)) * brent_trend
    
    # 5. Faster smoothing to improve responsiveness and reduce IC decay
    # DECAYLINEAR provides a better memory profile for alpha than simple EMA
    smoothed = DECAYLINEAR(raw_signal, 20)
    
    # 6. Rank-based normalization for final decision
    return RANK(smoothed)