from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and liquidity data for microstructure analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Calculate the deviation of Close from VWAP (pressure indicator)
    # A positive deviation suggests exhaustion, negative suggests buying pressure
    # Use EMA to smooth the microstructure signal to reduce noise-induced churn
    signal_raw = (close - vwap) / close
    smoothed_signal = EMA(signal_raw, 10)
    
    # Condition the signal on turnover to capture liquidity-beta effects
    # High-turnover names (higher liquidity) usually provide more reliable signals
    # Normalize across the cross-section to maintain factor stability
    factor = ZSCORE(smoothed_signal * EMA(turnover, 20))
    
    return factor