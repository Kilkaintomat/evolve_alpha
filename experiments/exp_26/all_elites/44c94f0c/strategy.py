from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, LOG, RANK, TS_RANK, TS_MEAN, TS_STD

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
    
    # 1. Overnight Gap Factor: captures non-trading hour momentum.
    overnight_gap = LOG(open_px / close_lag.replace(0, np.nan))
    rel_vol = vol / vol.rolling(60).mean()
    gap_signal = EMA(overnight_gap * rel_vol, 20)
    
    # 2. Daily Parkinson Range Volatility: captures intraday range risk.
    log_range = LOG(high / low)
    parkinson_vol = (log_range ** 2).rolling(20).mean().pow(0.5)
    
    # 3. Amihud liquidity ratio: captures price impact per unit volume.
    # More robust than Corwin-Schultz for identifying liquidity friction.
    amihud = (ret.abs() / (value + 1e-9)).rolling(60).mean()
    
    # 4. Short-term Reversal: 5-day return rank.
    # Strengthened signal by prioritizing it in final composition.
    reversal = -TS_RANK(ret, 5)
    
    # 5. Adaptive Scaling to ensure stability across regimes.
    def adaptive_scale(s):
        low_q = s.rolling(60).quantile(0.05)
        high_q = s.rolling(60).quantile(0.95)
        return (s - low_q) / (high_q - low_q + 1e-9)

    # 6. Composite Signal Construction: ZSCORE components with heightened reversal weight.
    # Reversal weight boosted to leverage its status as the strongest alpha source.
    comp = ZSCORE(gap_signal) - 0.5 * ZSCORE(adaptive_scale(parkinson_vol)) + 0.5 * ZSCORE(adaptive_scale(amihud)) + 2.0 * ZSCORE(reversal)
    
    # 7. Final Smoothing reduced to 15 to improve recency/responsiveness.
    smoothed_signal = EMA(comp, 15)
    
    return RANK(smoothed_signal)