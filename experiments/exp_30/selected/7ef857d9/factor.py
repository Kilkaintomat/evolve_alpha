from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data to compute microstructure-informed signals
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # Calculate volume-weighted price deviation to identify conviction-backed trends
    # Using a 10-bar window to improve recency-weighted RankICIR
    price_momentum = (close - vwap) / close
    
    # Weight by volume to favor moves with high liquidity participation
    # This reduces signal noise compared to pure price momentum
    conviction_signal = price_momentum * TS_MEAN(volume, 10)
    
    # Normalize across the cross-section to create a robust ranking
    # ZSCORE handles the scale differences across different stocks, improving RankIC
    return ZSCORE(conviction_signal.rolling(window=10).mean())