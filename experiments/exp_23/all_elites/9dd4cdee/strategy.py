from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Long-term trend signal: 60-day decay-weighted momentum
    # Captures persistent trends while reducing sensitivity to noise
    trend_signal = DECAYLINEAR(c, 60)
    
    # 2. Short-term microstructure signal: 5-day VWAP deviation
    # Mean-reversion component capturing institutional price pressure relative to intraday average
    micro_signal = -(c / vwap - 1)
    
    # 3. Hybridize signals: Combine trend and reversal components
    # This balances structural trend following with tactical mean-reversion
    raw_signal = trend_signal + micro_signal
    
    # 4. Volatility-scaling: Adjust for regime risk
    # 20-day rolling returns volatility dampens the signal during noisy market periods
    # This directly addresses the negative Martin ratio by stabilizing capital allocation
    vol_adj = TS_STD(ret, 20)
    scaled_signal = raw_signal / (vol_adj + 1e-6)
    
    # 5. Cross-sectional normalization: Ensure market neutrality
    # Using ZSCORE for robust cross-sectional ordering
    final_factor = ZSCORE(scaled_signal)
    
    return final_factor