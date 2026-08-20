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
    close_lag = close.shift(1)
    
    # 1. Overnight Gap Factor: captures non-trading hours behavior.
    # Log return from close to open; EMA 20 captures short-term persistent gaps.
    overnight_gap = LOG(open_px / close_lag.replace(0, np.nan))
    gap_signal = EMA(overnight_gap, 20)
    
    # 2. Corwin-Schultz spread estimator (simplified daily version):
    # Measures the bid-ask spread using the high-low relationship over a 20-bar window.
    # This captures liquidity frictions without relying on volume/value noise.
    ratio = (LOG(high / low))**2
    beta = ratio.rolling(2).max().rolling(20).mean()
    gamma = (LOG(high.rolling(2).max() / low.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma / (3 - 2 * np.sqrt(2)))
    illiquidity_proxy = spread.clip(0, 1)
    
    # 3. Multiplicative interaction: Gap signal scaled by illiquidity.
    # This weights overnight gaps by the difficulty of trading them (spread).
    raw_signal = gap_signal * illiquidity_proxy
    
    # 4. Final ZSCORE and ranking to ensure cross-sectional stability.
    # Using ZSCORE ensures the factor is comparable across different market regimes.
    return ZSCORE(raw_signal)