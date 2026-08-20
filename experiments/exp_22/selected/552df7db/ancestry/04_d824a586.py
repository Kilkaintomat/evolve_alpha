from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data efficiently for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure: VWAP-Close pressure (normalized ZSCORE)
    # Captures intraday mean-reversion pressure, robust to magnitude via normalization
    vwap_pressure = ZSCORE((vwap - c) / (c + 1e-9))

    # 2. Overnight component: Gap risk filtered by recent trend
    # Aligning gaps with 5-day momentum reduces noise from overnight volatility
    gap = (o / c.shift(1)) - 1.0
    trend_5d = (c / c.shift(5)) - 1.0
    overnight_gap = gap * np.sign(trend_5d)

    # 3. Momentum trend: Longer decay window (40) to reduce turnover and focus on persistence
    up_day = (c > c.shift(1)).astype(float)
    dn_day = (c < c.shift(1)).astype(float)
    trend_signal = DECAYLINEAR(up_day - dn_day, 40)

    # 4. Long-term trend anchor: Distance to 252-day high
    # Captures mean reversion or trend following features distinct from momentum
    dist_to_high = (c / TS_MAX(h, 252).replace(0.0, np.nan)) - 1.0

    # 5. Composite signal creation: Additive combination
    # Combine structural gaps, momentum, microstructure pressure, and dist-to-high
    raw_signal = trend_signal + vwap_pressure + overnight_gap + RANK(dist_to_high)

    # 6. Risk-management: Volatility scaling (252-day)
    # Normalizes cross-sectional signals by trailing volatility to ensure regime robustness
    hist_vol = TS_STD(ret, 252).replace(0.0, np.nan)
    vol_adjusted = raw_signal / (hist_vol + 1e-9)

    # 7. Final factor output: ZSCORE + Clipping (3 std) 
    # Improves tail stability and cross-sectional cross-comparison over simple rank-based methods
    final_factor = ZSCORE(vol_adjusted)
    return final_factor.clip(-3, 3)