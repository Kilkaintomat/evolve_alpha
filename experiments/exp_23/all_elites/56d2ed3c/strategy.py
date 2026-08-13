from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, DECAYLINEAR, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking relevant series to wide format (begin x secid)
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Compute VWAP-Close Divergence (MFI-style pressure indicator)
    # Captures execution pressure relative to the daily close
    divergence = (close - vwap) / (vwap + 1e-12)
    
    # 2. Weight by volume and smooth over a 20-day horizon
    # Volume weighting filters out low-conviction price moves
    # Decaylinear helps maintain persistent signals, reducing turnover
    vol_weighted_signal = volume * divergence
    smoothed_signal = DECAYLINEAR(vol_weighted_signal, 20)
    
    # 3. Apply volatility scaling to normalize signal impact
    # Dividing by trailing vol reduces sensitivity to noise-driven spikes
    vol_scale = TS_STD(close, 20) + 1e-12
    normalized_signal = smoothed_signal / vol_scale
    
    # 4. Final cross-sectional ranking
    # RANK ensures robustness to scale variations across liquid stock universe
    return RANK(normalized_signal)