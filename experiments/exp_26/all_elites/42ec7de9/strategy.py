from __future__ import annotations
import pandas as pd
from helper import EMA, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices for intraday and overnight decomposition
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Intraday vs Overnight Decomposition
    # Overnight: (Open/Close_prev - 1). Intraday: (Close/Open - 1).
    # Gaps often contain different information than midday trends.
    overnight_ret = (open_p / close.shift(1)) - 1
    intraday_ret = (close / open_p) - 1
    
    # 2. Liquidity-weighted short-term reversal (1-day lag)
    # Reversal of 1-day returns, weighted by relative volume to isolate institutional footprints.
    vol_rel = volume / volume.rolling(20).mean()
    reversal_signal = -((close / close.shift(1)) - 1) * vol_rel
    
    # 3. Combine into a cross-sectional signal
    # We rank components to ensure cross-sectional stability across the 50-name universe.
    # Focus on the mean reversion of the intraday move relative to the overnight gap.
    raw_signal = RANK(reversal_signal) + RANK(intraday_ret - overnight_ret)
    
    # 4. Final smoothing
    # EMA with 10-day span reduces churn (improves factor_autocorr) while reacting faster than the 20-day window.
    smoothed = EMA(raw_signal, 10)
    
    # Return ZSCORE to normalize cross-sectionally for the optimizer
    return ZSCORE(smoothed)