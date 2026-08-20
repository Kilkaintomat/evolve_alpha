from __future__ import annotations
import pandas as pd
import numpy as np
from helper import CORR, RANK, LOG, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract adjusted close and turnover for signal calculation
    # Unstacking ensures cross-sectional alignment per bar
    c = panel['adj_close'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    
    # Log return helps stationarize price data
    # LOG(c/SHIFT(c, 1)) provides a scale-invariant return measure
    ret = np.log(c / c.shift(1))
    
    # Normalize turnover using log to dampen the impact of liquidity spikes
    # This prevents extreme values from dominating the signal
    log_v = LOG(v + 1e-6)
    
    # Correlation between returns and liquidity serves as a proxy for 
    # informed order flow or microstructure pressure
    # Rolling window of 63 bars (quarterly) captures medium-term alpha persistence
    signal = CORR(ret, log_v, 63)
    
    # Apply DECAYLINEAR to smooth the ranking process
    # This reduces turnover and regularizes the signal decay
    smoothed = DECAYLINEAR(signal, 63)
    
    # Rank cross-sectionally to ensure beta-neutral book compatibility
    # The resulting factor ranks stocks by expected relative performance
    return RANK(smoothed)