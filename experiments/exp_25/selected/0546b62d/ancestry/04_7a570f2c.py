from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_STD, ZSCORE, CORR, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs: returns, volume, and closing prices for signal construction
    r = panel['ret'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # 1. Capture exhaustion/continuation via price-volume divergence
    # Institutional buying/selling often shows up as correlation between return and volume
    # 60-bar window provides enough depth to identify persistent patterns
    pv_divergence = CORR(r, v, 60)
    
    # 2. Normalize by longer-term volatility to ensure stability
    # 90-bar window avoids the high-churn sensitivites seen in 20-bar windows
    # Add 1e-9 to prevent division by zero
    vol_scale = TS_STD(r, 90)
    signal = pv_divergence / (vol_scale + 1e-9)
    
    # 3. Apply heavy linear decay to anchor the signal
    # DECAYLINEAR (60) forces a slower churn, reducing the turnover regularizer penalty 
    # and improving the RankIC information horizon
    smoothed = DECAYLINEAR(signal, 60)
    
    # 4. Final cross-sectional ranking
    # ZSCORE transforms the smoothed signal into a stable cross-sectional ranking
    return ZSCORE(smoothed)