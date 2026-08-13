from __future__ import annotations
import pandas as pd
from helper import ZSCORE, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract close and vwap for price-volume divergence
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    # Ratio of daily volume to turnover gives us a flow-metric
    t = panel['turnover'].unstack('secid')
    
    # Divergence between price and VWAP indicates potential liquidity imbalance
    # Price > VWAP with high turnover suggests aggressive buying
    # Price < VWAP with high turnover suggests aggressive selling
    divergence = (c - v) / c
    
    # Scale by turnover to ensure the signal is liquidity-aware
    # We use ZSCORE cross-sectionally to ensure stationarity
    factor = ZSCORE(divergence / (t + 1e-6))
    
    # Apply cross-sectional rank to stabilize final output and ensure it fits the harness
    return RANK(factor)