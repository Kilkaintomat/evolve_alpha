from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, DECAYLINEAR, TS_MEAN, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary pricing and volume data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = SHIFT(c, 1)
    vol = panel['volume'].unstack('secid')
    
    # 1. Microstructure: Volume-Price trend persistence
    # Use volume to weight the price change, identifying high-confidence flow-driven trends
    ret = (c / prev_c) - 1
    price_flow = ret * vol.rolling(20).mean()
    
    # 2. Overnight Gap: Structural microstructure shift
    # Captures the overnight information gap which often precedes intraday trend persistence
    gap = (o / prev_c) - 1
    
    # 3. Composite Signal: Combine gap and flow with cross-sectional rank normalization
    # Using rank ensures robustness against outliers in volume distributions
    raw_signal = RANK(price_flow) + RANK(gap)
    
    # 4. Decay and Ranking
    # DECAYLINEAR(60) reduces signal turnover significantly, aligning with target < 10x
    # Longer memory helps filter out noise compared to the previous 10-bar decay
    smoothed_signal = DECAYLINEAR(raw_signal, 60)
    
    # Return the normalized cross-sectional final signal
    return ZSCORE(smoothed_signal)