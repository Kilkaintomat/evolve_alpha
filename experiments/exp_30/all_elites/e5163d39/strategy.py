from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume data for liquidity-adjusted signals
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    
    # Mechanism: Calculate VWAP-to-Close ratio to detect liquidity-driven price anomalies
    # This captures the intraday 'pressure' where price deviates from the volume-weighted average
    signal = v / c
    
    # Apply EMA smoothing to the signal to persist alpha and reduce turnover/churn
    # Smoothing factor set to capture 10-bar trends, reducing the signal noise
    smoothed_signal = EMA(signal, 10)
    
    # Normalize the signal per bar to ensure consistent ranking across the cross-section
    # ZSCORE improves the stability of the RankIC calculation
    final_factor = ZSCORE(smoothed_signal)
    
    return final_factor