from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure: Normalized VWAP-Close pressure
    # Using ZSCORE for cross-sectional robustness
    vwap = panel['vwap'].unstack('secid')
    vwap_pressure = ZSCORE((vwap - c) / (c + 1e-9))

    # 2. Amihud liquidity proxy
    # Measures cost of trading relative to volume, proxying microstructure friction
    illiquidity = (np.abs(ret) / (v * c + 1e-6))
    amihud = RANK(illiquidity)

    # 3. Overnight component: Gap risk filtered by momentum
    # Using 5-day trend to align overnight noise with prevailing trend
    trend_5d = (c / c.shift(5)) - 1.0
    overnight_gap = RANK(((o / c.shift(1)) - 1.0) * np.sign(trend_5d))

    # 4. Momentum trend: Longer decay window (120) to reduce turnover
    # Captures persistence while minimizing high-frequency signal churn
    up_day = (c > c.shift(1)).astype(float)
    dn_day = (c < c.shift(1)).astype(float)
    trend_signal = DECAYLINEAR(up_day - dn_day, 120)

    # 5. Long-term trend anchor: Distance to 252-day high
    dist_to_high = RANK((c / TS_MAX(h, 252).replace(0.0, np.nan)) - 1.0)

    # 6. Composite signal creation
    # Combine diverse sources to reduce style-correlation
    raw_signal = trend_signal + vwap_pressure + overnight_gap + dist_to_high + amihud

    # 7. Risk-management: Volatility scaling (252-day)
    hist_vol = TS_STD(ret, 252).replace(0.0, np.nan)
    vol_adjusted = raw_signal / (hist_vol + 1e-9)

    # 8. Final signal: ZSCORE + 2-sigma clipping
    # Tighter clipping (2.0) improves stability against idiosyncratic daily shocks
    final_factor = ZSCORE(vol_adjusted)
    return final_factor.clip(-2, 2)