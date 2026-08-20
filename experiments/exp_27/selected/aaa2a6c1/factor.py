from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking price and volume components for vectorized computation
    # Using adj_close for momentum and vwap for volume-price deviation assessment
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # Calculate volume-weighted price pressure to capture microstructure frictions
    # Deviation of close from VWAP is a proxy for short-term liquidity-driven mispricing
    price_pressure = (close / vwap) - 1
    
    # Calculate 60-day average daily volume (ADV) to normalize signals
    # Normalization by ADV filters for liquidity, reducing noise from illiquid assets
    adv60 = TS_MEAN(volume, 60)
    adv60 = adv60.replace(0, 1e-6)
    
    # Signal construction: price pressure normalized by liquidity
    # We utilize a more persistent 60-day EMA to reduce churn and improve signal stability
    # The higher smoothing window targets a reduction in signal turnover as per family lineage
    raw_signal = price_pressure / adv60
    smoothed_signal = EMA(raw_signal, 60)
    
    # Apply cross-sectional ZSCORE to ensure the factor is relative and distribution-invariant
    # across the 50-stock universe. This standardizes the signal for the beta-neutral book projection.
    return ZSCORE(smoothed_signal)