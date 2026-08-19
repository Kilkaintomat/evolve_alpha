from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking base features to compute microstructure risk proxies
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Parkinson range volatility as a proxy for microstructure noise
    # High range relative to price indicates volatility and potential for reversal
    parkinson = (LOG(high / low)) ** 2
    
    # Normalize the signal by using recent return to identify mean-reversion
    # We use a 20-bar decay to prioritize current market state over stale history
    # This reduces signal churn and improves IC decay metrics
    raw_signal = -1.0 * (ret * DECAYLINEAR(parkinson, 20))
    
    # Cross-sectional ranking provides a continuous factor with tail separation
    # This stabilizes the book execution and avoids binary thresholds
    return ZSCORE(RANK(raw_signal))