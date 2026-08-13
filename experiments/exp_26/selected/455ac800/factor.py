from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector operations across secid
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    close_lag = close.shift(1)
    
    # 1. Overnight Gap Factor: captures non-trading hours behavior.
    # Using a 60-day EMA to reduce noise and lower signal turnover (addressing high-churn insight).
    overnight_gap = LOG(open_px / close_lag.replace(0, np.nan))
    rel_vol = vol / vol.rolling(60).mean() # Extended window for more stable volume basis
    gap_signal = EMA(overnight_gap * rel_vol, 60)
    
    # 2. Corwin-Schultz spread estimator (daily version):
    # Captures liquidity frictions robustly. Using a 60-day rolling window for stability.
    ratio = (LOG(high / low))**2
    beta = ratio.rolling(2).max().rolling(60).mean() # Smoother liquidity baseline
    gamma = (LOG(high.rolling(2).max() / low.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma / (3 - 2 * np.sqrt(2)))
    # Removed restrictive clipping to allow tail liquidity anomalies to persist.
    illiquidity_proxy = spread
    
    # 3. Additive signal synthesis instead of multiplicative to drive stability.
    # Combining Z-scored components ensures each leg contributes meaningfully.
    raw_signal = ZSCORE(gap_signal) + ZSCORE(illiquidity_proxy)
    
    # 4. Final ZSCORE for cross-sectional stability across market regimes.
    return ZSCORE(raw_signal)