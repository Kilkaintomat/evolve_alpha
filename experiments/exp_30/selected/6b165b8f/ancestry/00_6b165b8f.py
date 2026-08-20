from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price and volume data into wide format
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    adv20 = TS_MEAN(vol, 20) # 20-bar rolling average volume
    
    # Feature 1: Liquidity-weighted price deviation (VWAP vs Close)
    # This measures intraday pressure; stocks deviating from VWAP often mean-revert
    price_pressure = (vwap - close) / close
    
    # Feature 2: Relative trading activity (Volume / ADV)
    # High volume relative to the 20-bar average often signals exhaustion
    activity = vol / adv20
    
    # Combine into a composite signal
    # We use ZSCORE to ensure a continuous cross-sectional distribution, aiding ranking stability
    # Multiplying by activity helps filter for higher-conviction moves
    raw_signal = ZSCORE(price_pressure * activity)
    
    # Apply EMA smoothing to reduce rank-autocorrelation (turnover penalty)
    # Alpha 0.2 provides a 10-bar effective decay, dampening signal noise
    smoothed_factor = EMA(raw_signal, span=10)
    
    return smoothed_factor