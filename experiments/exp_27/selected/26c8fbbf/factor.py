from __future__ import annotations
import pandas as pd
from helper import ZSCORE, RANK, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract required daily components
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vw = panel['vwap'].unstack('secid')

    # 1. Microstructure: Normalized price-to-VWAP divergence
    # Measures liquidity pressure; close relative to VWAP identifies potential mean-reversion
    vwap_divergence = c / vw - 1

    # 2. Risk Adjustment: Parkinson volatility
    # Estimating range-based volatility to normalize the signal against noise
    parkinson_vol = (h - l) / (c + 1e-6)
    
    # 3. Composite Signal: Combine divergence with volatility penalty
    # Using ZSCORE locally to ensure cross-sectional comparability
    # Parkinson range acts as a denominator to dampen high-volatility moves
    raw_signal = ZSCORE(vwap_divergence) / (ZSCORE(parkinson_vol) + 2.0)

    # 4. Decay and Ranking
    # Apply DECAYLINEAR for recency-focused persistence and RANK for cross-sectional robustness
    # A 10-day decay reduces the autocorrelation while maintaining signal strength
    decayed_signal = DECAYLINEAR(raw_signal, 10)
    
    return RANK(decayed_signal)