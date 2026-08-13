from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs for microstructure analysis
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Price divergence (microstructure pressure): close vs VWAP
    # Captured as the relative difference to assess execution pressure
    div = (c - vwap) / (vwap + 1e-9)

    # 2. Volume-based pressure weight
    # High turnover relative to volume indicates intense liquidity-constrained price discovery
    vol_weight = val / (vol + 1e-9)
    
    # Combined signal: Interaction of price divergence and volume-weighted intensity
    # Normalizing by cross-sectional ZSCORE to ensure stable ranking across disparate price levels
    raw_signal = ZSCORE(div * vol_weight)

    # 3. Apply DECAYLINEAR to smooth the signal and reduce turnover
    # Expanding the decay window to 60 bars to prioritize information longevity and reduce rank churn
    smoothed_factor = DECAYLINEAR(raw_signal, 60)

    # Return final cross-sectional rank for long-only book eligibility
    return RANK(smoothed_factor)