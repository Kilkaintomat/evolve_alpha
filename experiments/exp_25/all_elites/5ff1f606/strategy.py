from __future__ import annotations
import pandas as pd
from helper import SHIFT, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price and volume metrics
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Calculate abnormal volume: current volume relative to 20-day mean
    # This captures liquidity surges that often precede price reversals
    avg_v = TS_MEAN(v, 20)
    abnormal_vol = v / avg_v
    
    # Calculate relative price-vwap divergence
    # Price moving away from vwap often indicates institutional momentum or exhaustion
    price_pressure = (c - vwap) / c
    
    # Combine abnormal volume with price pressure for a liquidity-conditioned signal
    # Use a longer window for stability (20 days) to lower turnover
    raw_signal = price_pressure * abnormal_vol
    
    # ZSCORE ensures the factor is stable across the cross-section,
    # preventing high-volatility names from dominating the long-only book
    return ZSCORE(raw_signal.rolling(window=20).mean())