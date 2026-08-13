from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components for microstructure signal
    # Close: daily closing price
    # Vwap: volume-weighted average price
    # Turnover: volume / shares outstanding (liquidity proxy)
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    t = panel['turnover'].unstack('secid')
    
    # Compute price divergence from VWAP (microstructure pressure)
    # Divergence from VWAP is a classic indicator of transient price pressure
    divergence = (c / v) - 1
    
    # Weight the divergence by the daily turnover ratio to focus on liquid moves
    # This filters out low-volume noise which often lacks persistence
    signal = divergence * t
    
    # Smooth the result with a rolling EMA to reduce signal churn and sensitivity to daily spikes
    # Half-life of 10 matches the observed signal decay horizon of ~11 bars
    smoothed_signal = EMA(signal, 10)
    
    # Apply cross-sectional ZSCORE to standardize the signal for the beta-neutral book
    # This ensures that the ranking is well-distributed and signal dispersion is maximized
    return ZSCORE(smoothed_signal)