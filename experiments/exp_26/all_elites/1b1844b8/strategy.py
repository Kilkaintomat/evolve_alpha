from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector operations across secid
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    close_lag = close.shift(1)
    
    # 1. Overnight Gap Factor: captures non-trading hours behavior.
    # Using a 40-day EMA to increase persistence and dampen noise.
    overnight_gap = LOG(open_px / close_lag.replace(0, np.nan))
    
    # 2. Additive Noise Filtering: Parkinson range vol to dampen high-volatility gaps
    # Parkinson range volatility captures high-low dispersion more effectively than just close returns.
    parkinson_vol = (LOG(high / (low + 1e-9))**2).rolling(20).mean().pow(0.5)
    gap_signal = EMA(overnight_gap / (parkinson_vol + 1e-9), 40)
    
    # 3. Corwin-Schultz spread estimator (daily version):
    # Captures liquidity frictions more robustly using high-low relationships.
    ratio = (LOG(high / low))**2
    beta = ratio.rolling(2).max().rolling(20).mean()
    gamma = (LOG(high.rolling(2).max() / low.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma / (3 - 2 * np.sqrt(2)))
    illiquidity_proxy = spread.clip(0.0, 1.0)

    # 4. Additive combination of signals for better cross-sectional stability.
    # Using ranks ensures that components with different scales don't dominate.
    raw_signal = RANK(gap_signal) + RANK(illiquidity_proxy)
    
    # 5. Final ZSCORE for cross-sectional stability across market regimes.
    return ZSCORE(raw_signal)