from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, ZSCORE, EMA, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Microstructure: Intraday VWAP pressure
    # Normalize pressure to identify short-term mean-reversion
    vwap_pressure = ZSCORE((vwap - c) / (c + 1e-9))

    # 2. Faster Reversal Component: 5-day return reversal
    # Captures short-term overreaction; helps improve IC decay horizon
    ret_5d = c.pct_change(5)
    reversal = -RANK(ret_5d)

    # 3. Momentum trend: 60-day DECAYLINEAR for persistence
    # Helps maintain thematic alignment without excess churn
    up_day = (c > c.shift(1)).astype(float)
    dn_day = (c < c.shift(1)).astype(float)
    trend_signal = DECAYLINEAR(up_day - dn_day, 60)

    # 4. Liquidity Filter: Amihud-style proxy
    # Value / |ret| provides a proxy for liquidity depth
    # Use LOG scaling to handle extreme outliers in thin names
    amihud = np.log(val / (np.abs(ret) + 1e-6) + 1.0)
    liq_factor = RANK(amihud)

    # 5. Composite signal creation
    # Aggregating anomalies; use liquidity to weigh the strength of the signal
    raw_signal = (trend_signal + vwap_pressure + reversal) * liq_factor
    
    # 6. Final normalization and smoothing
    # Use EMA to persist signal and dampen daily turnover
    final_factor = ZSCORE(EMA(raw_signal, 10))

    # 7. Risk-management: Scale factor by inverse 60-day volatility
    # Faster vol window adapts better to regime shifts than 252-day
    hist_vol = TS_STD(ret, 60).replace(0.0, np.nan)
    
    return final_factor / (hist_vol + 1e-9)