from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_CORR, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    v = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Calculate abnormal turnover: ratio of current turnover to 60-day mean
    # This identifies stocks with abnormal liquidity pressure independently of price
    abnormal_vol = turnover / (TS_MEAN(turnover, 60) + 1e-9)
    
    # Calculate rank correlation of returns and volume over a 30-day window
    # Rank-based correlation is more robust to noise and focuses on flow intensity
    ret_vol_corr = TS_CORR(RANK(ret), RANK(v), 30)
    
    # Calculate decay-weighted volatility normalization for returns
    # DECAYLINEAR adapts to recent volatility shifts better than static Windows
    vol_norm = DECAYLINEAR(ret.abs(), 20) + 1e-9
    
    # Combine the microstructure signal (return-volume relation) with abnormal volume
    # The interaction captures volume-confirmed price momentum vs liquidity exhaustion
    raw_signal = (ret_vol_corr * abnormal_vol) / vol_norm
    
    # Apply EMA smoothing to stabilize the cross-sectional ranking and reduce turnover
    # 30-day window aligns with the requirement for slow, low-churn rankings
    smoothed_signal = EMA(raw_signal, 30)
    
    # Standard cross-sectional ranking for long-only book construction
    return RANK(smoothed_signal)