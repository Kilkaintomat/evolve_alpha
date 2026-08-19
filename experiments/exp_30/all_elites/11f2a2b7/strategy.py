from __future__ import annotations
import pandas as pd
from helper import EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price and volume metrics to wide format
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    low = panel['low'].unstack('secid')
    high = panel['high'].unstack('secid')
    
    # Calculate intraday volatility (Parkinson range proxy) for denominator normalization
    # This prevents extreme values during low volatility sessions
    range_vol = ((high / low).apply(lambda x: x.rolling(20).mean()))
    
    # VWAP-Close divergence: (close - vwap) / vwap
    # This is a classic indicator of intraday buying/selling pressure
    divergence = (close - vwap) / (vwap + 1e-8)
    
    # Normalize by volatility to create a more stable z-score-like signal
    # Add a small epsilon to denominator to avoid division by zero
    normalized_signal = divergence / (range_vol + 1e-6)
    
    # Multiply by turnover ratio to ensure signal strength is aligned with liquidity
    # This filters for stocks where price pressure is most actionable
    liquidity_adjusted = normalized_signal * turnover
    
    # Apply significant EMA smoothing (60-bar) to improve signal persistence
    # This significantly reduces turnover relative to the original 20-bar window
    factor = EMA(liquidity_adjusted, 60)
    
    return factor