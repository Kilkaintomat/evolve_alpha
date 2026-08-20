from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, LOG, RANK, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives for vector operations
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    close_lag = close.shift(1)
    
    # 1. Overnight Gap with relative volume: captures sentiment persistence
    # Using 60d EMA to smooth noise, matching the institutional interest cycle
    overnight_gap = LOG(open_px / close_lag.replace(0, np.nan))
    rel_vol = vol / vol.rolling(60).mean().replace(0, np.nan)
    gap_signal = EMA(overnight_gap * rel_vol, 60)
    
    # 2. Short-term microstructure reversal
    # Captures mean reversion in liquidity-constrained names; 5d window is standard for microstructure
    reversal_signal = -TS_RANK(ret, 5)
    
    # 3. Parkinson Volatility: proxy for microstructure risk
    # Using ZSCORE of the rolling mean to avoid arbitrary hard-clipping and adapt to regime volatility
    log_range = LOG(high / low)
    parkinson_vol = (log_range ** 2).rolling(20).mean().pow(0.5)
    
    # 4. Corwin-Schultz Spread Estimator (daily proxy)
    # Normalizing with ZSCORE ensures the spread component contributes balance to the ensemble
    ratio = (LOG(high / low))**2
    beta = ratio.rolling(2).max().rolling(20).mean()
    spread = np.sqrt(8 * beta) / 3
    
    # 5. Additive Composite Construction:
    # Ensemble combines sentiment (gap), mean reversion (reversal), and risk (vol/spread)
    # ZSCORE forces stationarity across components for better B2 projection performance
    raw_signal = ZSCORE(gap_signal) + ZSCORE(reversal_signal) - 0.5 * ZSCORE(parkinson_vol) + 0.3 * ZSCORE(spread)
    
    # 6. Final RANK normalization to enforce uniform distribution
    # This mitigates the impact of extreme values and keeps signal turnover under control
    return RANK(raw_signal)