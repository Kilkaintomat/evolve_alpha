from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c_prev = c.shift(1)
    
    # 1. Overnight Gap: Core short-term alpha signal
    # Measures the reaction to news/information flow overnight
    gap = (o / c_prev) - 1
    
    # 2. Parkinson Volatility: Measure of recent microstructure friction
    # Use high/low ratio to proxy volatility instead of returning to price-based measures
    parkinson_vol = (np.log(h / l) ** 2).rolling(5).mean()
    
    # 3. Interaction Mechanism: Gap modulated by inverse volatility
    # Alpha is stronger when volatility is low, as information is reflected more accurately
    # We use a 1/(vol + epsilon) to capture the precision of the gap signal
    raw_signal = gap / (parkinson_vol + 1e-6)
    
    # 4. Cross-sectional normalization
    # Using a 5-bar rolling ZSCORE to maintain signal adaptation without aggressive smoothing
    # This replaces the DECAYLINEAR, keeping the signal responsive but normalized
    return ZSCORE(raw_signal.rolling(5).mean())