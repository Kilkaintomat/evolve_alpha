from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volumes for microstructure and liquidity analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # Calculate volume-weighted price pressure (VWAP vs Close)
    # Divergence indicates institutional accumulation or distribution pressure
    price_pressure = (vwap / close) - 1.0
    
    # Calculate abnormal volume to confirm the price pressure significance
    # Volume / 20-bar mean volume highlights high-conviction events
    mean_vol = volume.rolling(20).mean()
    abnormal_vol = volume / mean_vol.replace(0, 1e-6)
    
    # Combine pressure with volume confirmation (interaction term)
    # Stocks with high pressure and high volume are prioritized
    raw_signal = price_pressure * abnormal_vol
    
    # Apply EMA smoothing over 60 bars to reduce signal turnover and enhance persistence
    # A 60-bar window aligns with the structural horizon of institutional liquidity
    smoothed_signal = EMA(raw_signal, 60)
    
    # Rank cross-sectionally to provide a stable, long-only ranking
    # ZSCORE standardizes the output across the universe
    return ZSCORE(smoothed_signal)