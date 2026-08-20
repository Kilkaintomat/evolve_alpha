from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary primitives for microstructure calculation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Overnight Gap: Captures microstructure inefficiencies in price discovery
    # Using O/C_prev avoids intraday noise and focuses on overnight sentiment
    gap = (o / c_prev) - 1

    # 2. Parkinson Range Volatility: Estimate of true price dispersion
    # Parkinson range is a more robust volatility measure than simple returns
    parkinson = (np.log(h / l + 1e-9)**2) / (4 * np.log(2))
    
    # 3. Volatility-Adjusted Gap
    # Condition the overnight gap signal by short-term volatility to weight 
    # significant price discovery events over noisy fluctuations
    raw_signal = gap / (parkinson.rolling(5).mean() + 1e-9)

    # 4. Cross-sectional Ranking
    # Directly ranking the signal avoids the path-dependency of DECAYLINEAR
    # and reduces rank autocorrelation as requested by insights
    return RANK(raw_signal)