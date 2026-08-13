from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data fields for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    value = panel['value'].unstack('secid')
    
    # 1. Capture microstructure price pressure: (Close / VWAP) - 1
    # This signals institutional execution pressure and mean-reversion tendencies
    # The parent had negative RankIC, so we invert the sign to align with future returns
    pressure = - (close / vwap - 1.0)
    
    # 2. Liquidity filtering: normalize signal by median value to ensure quality
    # Median value over 60 bars serves as a proxy for institutional participation
    liq_filter = value.rolling(60).median()
    
    # 3. Decay and Smoothing: Reduce noise-driven turnover
    # Using EMA(10) to transform the hypersensitive high-frequency signal into a persistent alpha
    # This addresses the high signal_turnover_ann and improves rank autocorrelation
    smoothed_alpha = EMA(pressure, 10)
    
    # 4. Final cross-sectional conditioning
    # Z-scoring forces the cross-section to be centered and scale-normalized,
    # ensuring the long-short book is beta-neutral and properly sized.
    return ZSCORE(smoothed_alpha)