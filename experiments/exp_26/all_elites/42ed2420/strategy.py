from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, LOG, RANK, TS_RANK, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector operations across secid
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    close_lag = close.shift(1)
    
    # 1. Overnight Gap Factor: captures non-trading hour momentum, more responsive EMA(20)
    overnight_gap = LOG(open_px / close_lag.replace(0, np.nan))
    rel_vol = vol / vol.rolling(60).mean().replace(0, np.nan)
    gap_signal = EMA(overnight_gap * rel_vol, 20) 
    
    # 2. Liquidity shock measure: relative turnover deviation vs 20-day mean
    # Captured to replace redundant parkinson_vol component
    avg_turnover = vol.rolling(20).mean()
    liquidity_shock = (vol - avg_turnover) / (vol.rolling(20).std() + 1e-9)
    
    # 3. Short-term Reversal: 20-day return rank for better stability
    # Lengthened to 20 to improve reliability over the previous 5-day window
    reversal = -TS_RANK(ret, 20)
    
    # 4. Adaptive Scaling to ensure stability across regimes (window 63)
    def adaptive_scale(s, window=63):
        low_q = s.rolling(window).quantile(0.05)
        high_q = s.rolling(window).quantile(0.95)
        return (s - low_q) / (high_q - low_q + 1e-9)

    # 5. Composite Signal Construction: ZSCORE components
    # Integrate gap, liquidity shock, and reversal with dynamic scaling
    comp = (ZSCORE(gap_signal) 
            + 0.5 * ZSCORE(adaptive_scale(liquidity_shock)) 
            + 1.5 * ZSCORE(reversal))
    
    # 6. Final Smoothing: 20 bars to balance responsiveness vs turnover
    smoothed_signal = EMA(comp, 20)
    
    return RANK(smoothed_signal)