from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, ZSCORE, EMA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-9)
    
    # 1. Amihud Liquidity Factor: |ret| / value
    # Higher values indicate lower liquidity (illiquid). We want to avoid these.
    amihud = (ret.abs() / val).rolling(20).mean()
    
    # 2. Microstructure: Gap vs Daily range ratio
    # Measures gap relative to recent volatility; normalized via ZSCORE
    gap = (o / c.shift(1)) - 1.0
    gap_rel = ZSCORE(gap / (ret.abs().rolling(20).mean() + 1e-9))

    # 3. Momentum trend: Use 60-day DECAYLINEAR to catch persistent trends
    up_day = (c > c.shift(1)).astype(float)
    dn_day = (c < c.shift(1)).astype(float)
    trend_signal = DECAYLINEAR(up_day - dn_day, 60)

    # 4. Composite signal creation
    # Combine anomalies and penalize illiquid names
    raw_signal = ZSCORE(trend_signal + gap_rel - RANK(amihud))
    
    # 5. Robustness: Dynamic quantile-based clipping
    # Winsorize to [0.05, 0.95] to adapt to changing cross-sectional distributions
    q_low = raw_signal.quantile(0.05, axis=1)
    q_high = raw_signal.quantile(0.95, axis=1)
    final_factor = raw_signal.clip(q_low, q_high, axis=0)

    # 6. Risk-management: Scale factor by inverse 60-day trailing volatility
    # Faster window (60-day) helps adapt to regime shifts better than 252-day
    hist_vol = TS_STD(ret, 60).replace(0.0, np.nan)
    
    # Final return smoothed by EMA to reduce immediate churn
    return EMA(final_factor / (hist_vol + 1e-9), 10)