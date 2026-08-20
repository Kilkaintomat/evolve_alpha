from __future__ import annotations
import pandas as pd
from helper import ZSCORE, TS_MEAN, SCALE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs: Close price, VWAP, and Volume
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # Component 1: Microstructure pressure (VWAP divergence)
    # Captures price-volume liquidity friction, normalized cross-sectionally to ensure stability
    vwap_dev = ZSCORE(c / vw - 1)
    
    # Component 2: Abnormal Volume (Liquidity-condition anomaly)
    # Measures how far volume deviates from its 20-day mean, acting as a liquidity tension signal
    v_mean = TS_MEAN(v, 20)
    abnormal_v = ZSCORE(v / v_mean - 1)
    
    # Strategy: Combine microstructure pressure with volume anomalies
    # Using ZSCORE on the sum to ensure components are equally contributing to the ranking
    # VWAP divergence captures reversal tendencies, while abnormal volume flags liquidity shocks
    combined_signal = ZSCORE(vwap_dev + 0.8 * abnormal_v)
    
    # Apply scaling to keep the signal within a standard range for the cross-sectional ranking
    return SCALE(combined_signal)