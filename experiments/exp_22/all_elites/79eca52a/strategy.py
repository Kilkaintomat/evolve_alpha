from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data efficiently for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure: VWAP-Close pressure (normalized ZSCORE)
    # Captures intraday mean-reversion pressure, robust to magnitude via normalization
    vwap_pressure = ZSCORE((vwap - c) / (c + 1e-9))

    # 2. Overnight component: Gap risk filtered by recent trend
    # Only use gaps that align with the 5-day momentum to filter noise
    gap = (o / c.shift(1)) - 1.0
    trend_5d = (c / c.shift(5)) - 1.0
    overnight_gap = gap * np.sign(trend_5d)

    # 3. Momentum trend: Longer decay window (60) to reduce turnover and focus on persistence
    # DecayLinear avoids the fragility of plain moving averages by prioritizing recent data
    up_day = (c > c.shift(1)).astype(float)
    dn_day = (c < c.shift(1)).astype(float)
    trend_signal = DECAYLINEAR(up_day - dn_day, 60)

    # 4. Composite signal creation: Additive combination
    # Combines structural gaps, momentum, and microstructure pressure
    raw_signal = trend_signal + vwap_pressure + overnight_gap

    # 5. Risk-management: Volatility scaling (252-day)
    # Normalizes across regimes; replace 0 vol with NaN to avoid division by zero
    hist_vol = TS_STD(ret, 252).replace(0.0, np.nan)
    vol_adjusted = raw_signal / (hist_vol + 1e-9)

    # 6. Final factor output: ZSCORE + Clipping (3 std) 
    # Improves tail stability and cross-sectional cross-comparison over simple RANK
    final_factor = ZSCORE(vol_adjusted)
    return final_factor.clip(-3, 3)