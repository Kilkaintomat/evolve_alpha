from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data efficiently for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, np.nan)
    brent = panel['brent'].unstack('secid')

    # 1. Microstructure: VWAP-Close pressure normalized by ZSCORE
    vwap_pressure = ZSCORE((vwap - c) / (c + 1e-9))

    # 2. Liquidity Alpha: Amihud illiquidity proxy (rank-based)
    # Captures liquidity constraints which perform well in mean reversion
    amihud = abs(ret) / (val + 1e-6)
    amihud_signal = -RANK(amihud)

    # 3. Overnight component: Gap risk filtered by volatility
    gap = (o / c.shift(1)) - 1.0
    vol_20d = TS_STD(ret, 20).replace(0.0, np.nan)
    overnight_gap = ZSCORE(gap / (vol_20d + 1e-9))

    # 4. Momentum trend: Capture persistence without redundancy
    up_day = (c > c.shift(1)).astype(float)
    dn_day = (c < c.shift(1)).astype(float)
    trend_signal = DECAYLINEAR(up_day - dn_day, 60)

    # 5. Macro-Conditioned Tilt: Brent trend sensitivity
    # Multiply components by trend direction to gate signal by macro regime
    brent_trend = (brent - brent.shift(60)) / brent.shift(60)
    macro_tilt = np.sign(brent_trend)

    # 6. Composite signal: additive combination of structural signals
    # Standardized components ensure contribution to cross-sectional ranks
    raw_signal = (trend_signal + vwap_pressure + overnight_gap + amihud_signal) * macro_tilt

    # 7. Final factor: Stability layer via EMA
    # Removed clip to ensure tail information is preserved
    final_factor = EMA(ZSCORE(raw_signal), 20)
    
    return final_factor