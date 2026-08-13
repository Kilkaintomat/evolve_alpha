from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, ZSCORE, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components for microstructure and liquidity analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Calculate relative price pressure: how the close price diverges from the VWAP
    # This captures short-term microstructure inefficiency (price pressure)
    price_pressure = (close / vwap) - 1
    
    # Normalize by turnover to prevent high-liquidity stocks from dominating the signal
    # This mitigates liquidity-driven noise that hurts beta-neutral performance
    normalized_pressure = price_pressure / (turnover + 1e-9)
    
    # Apply DECAYLINEAR smoothing to reduce signal turnover and improve persistence
    # 60-day window aligns with medium-term structural trends
    smoothed = DECAYLINEAR(normalized_pressure, 60)
    
    # Convert to cross-sectional ranks and apply ZSCORE to stabilize output
    # Ensures the factor is comparable across the cross-section
    return ZSCORE(RANK(smoothed))