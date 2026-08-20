from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for wide-format cross-sectional computation
    close = panel['close'].unstack('secid')
    open_price = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Microstructure: Overnight gap captures information leakage
    # Use shift(1) for previous bar close to avoid lookahead
    prev_close = close.shift(1)
    gap = np.log(open_price / prev_close)
    
    # 2. Volume-based conviction: Abnormal volume filter
    # Measures institutional accumulation relative to recent trend
    avg_vol = TS_MEAN(volume, 60)
    abnormal_vol = volume / (avg_vol + 1e-9)
    
    # 3. Combined microstructure signal: gap * volume conviction
    # Product captures the conditional strength of the price jump
    signal = gap * abnormal_vol
    
    # 4. Stabilize with DECAYLINEAR to improve persistence and reduce turnover cost
    # Decay window of 60 days balances responsiveness and turnover management
    smoothed_signal = DECAYLINEAR(signal, 60)
    
    # 5. Return cross-sectional rank for beta-neutral book construction
    # RANK ensures robustness and standardizes exposures
    return RANK(smoothed_signal)