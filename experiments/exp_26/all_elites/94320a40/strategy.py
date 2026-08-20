from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, LOG, RANK, TS_RANK, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector operations across secid
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    close_lag = close.shift(1)
    
    # 1. Overnight Gap Factor: captures non-trading hour momentum
    overnight_gap = LOG(open_px / close_lag.replace(0, np.nan))
    rel_vol = vol / vol.rolling(60).mean()
    gap_signal = EMA(overnight_gap * rel_vol, 40) # Increased smoothing to improve consistency
    
    # 2. Daily Parkinson Range Volatility: captures intraday range risk
    log_range = LOG(high / low)
    parkinson_vol = (log_range ** 2).rolling(20).mean().pow(0.5)
    
    # 3. Amihud liquidity ratio: captures price impact per unit volume
    amihud = (ret.abs() / (value + 1e-9)).rolling(60).mean()
    
    # 4. Short-term Reversal: 5-day return rank
    # Reduced weight from 2.0 to 1.2 to balance alpha decay vs turnover
    reversal = -TS_RANK(ret, 5)
    
    # 5. Adaptive Scaling to ensure stability across regimes
    def adaptive_scale(s, window=126):
        # Increased window to 126 to prevent overfitting to short-term noise
        low_q = s.rolling(window).quantile(0.05)
        high_q = s.rolling(window).quantile(0.95)
        return (s - low_q) / (high_q - low_q + 1e-9)

    # 6. Composite Signal Construction: ZSCORE components
    # Added a simple volatility scaling factor to improve Martin Recency (dampen in high vol)
    vol_gate = 1.0 / (TS_STD(ret, 20) + 1e-9)
    
    comp = (ZSCORE(gap_signal) 
            - 0.3 * ZSCORE(adaptive_scale(parkinson_vol)) 
            + 0.3 * ZSCORE(adaptive_scale(amihud)) 
            + 1.2 * ZSCORE(reversal)) * vol_gate
    
    # 7. Final Smoothing increased to 40 to favor structural persistence
    smoothed_signal = EMA(comp, 40)
    
    return RANK(smoothed_signal)