from __future__ import annotations
import pandas as pd
from helper import TS_RANK, EMA, SHIFT, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract data for momentum and volatility calculations
    # Using adj_close for momentum as it accounts for dividends and splits
    close = panel['adj_close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # 1. Calculate medium-term price momentum (20-day lookback)
    # Momentum provides the directional alpha component
    mom = (close / SHIFT(close, 20)) - 1
    
    # 2. Calculate volatility scaling using daily High/Low range (Parkinson proxy)
    # This dampens signals in noisy or volatile regimes to improve consistency
    range_vol = (high / (low + 1e-12)).rolling(20).mean()
    vol_dampener = 1.0 / (range_vol + 0.1)
    
    # 3. Combine momentum with volatility dampening
    # This interaction prioritizes trends that emerge in lower-volatility periods
    factor = mom * vol_dampener
    
    # 4. Apply a slow EMA to drive down turnover and enforce persistency
    # Span=60 ensures the signal remains robust across multi-day regimes
    # This directly addresses the lineaged signal turnover issues
    smoothed_factor = EMA(factor, 60)
    
    # 5. Return the cross-sectional rank of the smoothed signal
    # Ranking ensures the factor is usable as a cross-sectional alpha
    return TS_RANK(smoothed_factor, 30)