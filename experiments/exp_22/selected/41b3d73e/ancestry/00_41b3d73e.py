from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, TS_MAX, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data efficiently for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0.0, np.nan)
    
    # 1. Microstructure: Amihud illiquidity to capture liquidity risk premium
    # ZSCORE normalization makes it robust to magnitude scale
    ill = abs(ret) / (val + 1e-9)
    amihud = -ZSCORE(EMA(ill, 20))

    # 2. Overnight component: Gap risk filtered by 20-day vol
    # Scaling reduces exposure to unpredictable overnight gaps
    gap = (o / c.shift(1)) - 1.0
    vol_20d = TS_STD(ret, 20).replace(0.0, np.nan)
    overnight_gap = gap / (vol_20d + 1e-9)

    # 3. Long-term trend anchor: Distance to 252-day high
    dist_to_high = (c / TS_MAX(h, 252).replace(0.0, np.nan)) - 1.0

    # 4. Composite signal construction
    # Additive combination of structural signals
    raw_signal = amihud + overnight_gap + RANK(dist_to_high)

    # 5. Regime-aware risk management: 60-day EMA volatility scaling
    # Dynamic scaling prevents regime-bias better than static 252-day scaling
    vol_60d = EMA(TS_STD(ret, 20).pow(2), 60).pow(0.5).replace(0.0, np.nan)
    vol_adjusted = raw_signal / (vol_60d + 1e-9)

    # 6. Final factor: Faster 10-bar EMA smoothing
    # Faster decay reduces signal lag while maintaining sufficient stationarity
    final_factor = EMA(ZSCORE(vol_adjusted), 10)
    return final_factor