from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for cross-sectional processing
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    v = panel['value'].unstack('secid')
    
    # Calculate volume-weighted price divergence (price-volume interplay)
    # This captures microstructure friction by measuring how far price
    # deviates from vwap, scaled by dollar volume to prioritize liquid names.
    divergence = (vwap - c) / c
    vol_weight = RANK(v)
    weighted_signal = divergence * vol_weight
    
    # Apply EMA smoothing to the signal to increase rank persistence
    # and reduce turnover, addressing the harmful high-turnover insight.
    # 10-day window balances responsiveness and signal decay.
    smoothed_factor = EMA(weighted_signal, 10)
    
    # Cross-sectional ranking ensures we focus on relative performance
    # across the liquid universe.
    return ZSCORE(smoothed_factor)