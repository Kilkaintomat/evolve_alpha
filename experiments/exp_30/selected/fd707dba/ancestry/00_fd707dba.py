from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Capture Microstructure Anomaly: Price-Volume Divergence
    # Divergence between close and vwap captures liquidity-sensitive execution frictions
    micro_divergence = (close - vwap) / (close + 1e-9)
    
    # 2. Capture Structural Anomaly: Overnight Gap Reversal
    # Normalized by recent volume to filter noise and focus on institutional-driven gaps
    prev_close = SHIFT(close, 1)
    gap = (open_p - prev_close) / prev_close.replace(0, 1e-6)
    avg_vol = TS_MEAN(volume, 60)
    volume_ratio = volume / (avg_vol + 1e-9)
    gap_signal = -1.0 * gap / (1.0 + volume_ratio)
    
    # 3. Combine and Smooth
    # Combining features adds signal diversity while DECAYLINEAR reduces turnover
    combined = gap_signal - 0.5 * micro_divergence
    smoothed_signal = DECAYLINEAR(combined, 150)
    
    # 4. Final Ranking
    # ZSCORE ensures stable cross-sectional distribution for the long-only book
    return ZSCORE(smoothed_signal)