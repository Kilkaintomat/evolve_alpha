from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, LOG, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector operations across secid
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close_lag = close.shift(1)
    
    # 1. Overnight Gap Factor: captures non-trading hours behavior.
    # Using a 5-period EMA to capture faster decay of information, improving the IC decay horizon.
    overnight_gap = LOG(open_px / close_lag.replace(0, np.nan))
    gap_signal = EMA(overnight_gap, 5)
    
    # 2. Intraday Residual: Balancing term to subtract out noise.
    # Capturing the open-to-close drift to verify the gap conviction.
    intraday_return = LOG(close / open_px)
    balanced_gap = gap_signal - EMA(intraday_return, 5)
    
    # 3. Corwin-Schultz spread estimator (simplified daily version):
    # Captures microstructure frictions.
    ratio = (LOG(high / low))**2
    beta = ratio.rolling(2).max().rolling(20).mean()
    gamma = (LOG(high.rolling(2).max() / low.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma / (3 - 2 * np.sqrt(2)))
    
    # 4. Volatility adjustment and tightening the spread clip.
    # Adjusting for volatility prevents the bias where high-vol regimes artificially inflate spread measurements.
    vol_adj = TS_STD(close.pct_change(), 20) + 1e-9
    illiquidity_proxy = (spread / vol_adj).clip(0, 0.5)
    
    # 5. Multiplicative interaction: Balanced gap scaled by filtered illiquidity.
    raw_signal = balanced_gap * illiquidity_proxy
    
    # 6. Final ZSCORE and ranking to ensure cross-sectional stability.
    return ZSCORE(raw_signal)