from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for cross-sectional processing
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    close_lag = close.shift(1)
    
    # 1. Overnight Gap: Capture mean reversion from overnight sentiment
    gap = (open_p - close_lag) / (close_lag + 1e-9)
    
    # 2. Intraday Momentum: Capture session-long drift
    intra = (close / open_p) - 1.0
    
    # 3. Volume-Weighted Trend: Measure institutional conviction
    # Use a longer 90-bar window to reduce turnover and increase signal persistence
    vw_trend = EMA(ret * vol, 90) / (EMA(vol, 90) + 1e-9)
    
    # 4. Signal Synthesis: Combine mechanisms with longer horizons
    # Reversal component (gap/intra) vs trend component (vw_trend)
    raw_signal = -RANK(gap) - RANK(intra) + RANK(vw_trend)
    
    # 5. Volume-Based Regime Filter: Distinguish liquidity-driven moves
    # Standardize by 60d average to identify abnormal volume activity
    vol_mean_60 = vol.rolling(60).mean()
    vol_regime = vol / (vol_mean_60 + 1e-9)
    vol_gate = np.tanh(vol_regime)
    
    # 6. Final signal processing with Z-score normalization
    # Scaling by vol_gate dampens noise in illiquid or low-participation regimes
    final_signal = raw_signal * vol_gate
    
    return ZSCORE(final_signal)