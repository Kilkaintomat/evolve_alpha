from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, TS_MAX, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data efficiently for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure: VWAP-Close pressure normalized by ZSCORE
    # Captures mean-reversion pressure; ZSCORE makes it robust to magnitude scale
    vwap_pressure = ZSCORE((vwap - c) / (c + 1e-9))

    # 2. Overnight component: Gap risk filtered by volatility (less noisy than sign-momentum)
    # Using trailing vol to scale exposure reduces impact of unpredictable overnight gaps
    gap = (o / c.shift(1)) - 1.0
    vol_20d = TS_STD(ret, 20).replace(0.0, np.nan)
    overnight_gap = gap / (vol_20d + 1e-9)

    # 3. Momentum trend: Increased window to 90 to capture more stable, persistent trends
    up_day = (c > c.shift(1)).astype(float)
    dn_day = (c < c.shift(1)).astype(float)
    trend_signal = DECAYLINEAR(up_day - dn_day, 90)

    # 4. Long-term trend anchor: Distance to 252-day high
    dist_to_high = (c / TS_MAX(h, 252).replace(0.0, np.nan)) - 1.0

    # 5. Composite signal: additive combination of structural signals
    # Standardized components ensure equal contribution to cross-sectional ranks
    raw_signal = trend_signal + vwap_pressure + overnight_gap + RANK(dist_to_high)

    # 6. Risk-management: Volatility scaling (252-day) prevents regime-bias
    hist_vol = TS_STD(ret, 252).replace(0.0, np.nan)
    vol_adjusted = raw_signal / (hist_vol + 1e-9)

    # 7. Final factor: ZSCORE + Stricter 2.0 clipping to improve tail stability
    # Reduced clipping threshold limits influence of extreme idiosyncratic daily moves
    final_factor = EMA(ZSCORE(vol_adjusted), 20)
    return final_factor.clip(-2, 2)