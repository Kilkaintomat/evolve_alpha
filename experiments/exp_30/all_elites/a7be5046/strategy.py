from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume for feature construction
    close = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    
    # Calculate volume-weighted price trend: VWAP/Close ratio captures intraday liquidity pressure
    # A low ratio implies the asset is trading below its volume-weighted average, signaling potential reversal
    raw_signal = vwap / close
    
    # Apply EMA smoothing (20 bars) to reduce signal noise and turnover
    # Persistence is required to ensure the signal survives the execution lag and costs
    smoothed_signal = EMA(raw_signal, 20)
    
    # Cross-sectional normalization improves dispersion and stabilizes the ranking
    # Relative ordering is what the simulator rewards; ZSCORE ensures zero mean, unit variance
    factor = ZSCORE(smoothed_signal)
    
    return factor