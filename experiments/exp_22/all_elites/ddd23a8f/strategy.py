from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure: VWAP-Close pressure (mean-reversion)
    # ZSCORE makes it robust to magnitude scale
    vwap = panel['vwap'].unstack('secid')
    vwap_pressure = ZSCORE((vwap - c) / (c + 1e-9))

    # 2. Liquidity: Amihud-style proxy (illiquidity ratio)
    # Replaces redundant distance-to-high to reduce style correlation
    illiquidity = (np.abs(ret) / (val + 1e-9)).rolling(20).mean()
    liq_factor = -RANK(illiquidity)

    # 3. Overnight: Volatility-adjusted gap (more stable than simple momentum)
    gap = (o / c.shift(1)) - 1.0
    vol_20d = TS_STD(ret, 20).replace(0.0, np.nan)
    overnight_gap = gap / (vol_20d + 1e-9)

    # 4. Momentum trend: Optimized window for faster response
    # Reduced from 90 to 45 to address the slow signal issue
    up_day = (c > c.shift(1)).astype(float)
    dn_day = (c < c.shift(1)).astype(float)
    trend_signal = DECAYLINEAR(up_day - dn_day, 45)

    # 5. Macro-conditioning: Multiply by FX trend
    # Capture sensitivity to USDRUB regime
    fx_trend = np.sign(fx.pct_change(20))

    # 6. Composite signal
    raw_signal = (trend_signal + vwap_pressure + overnight_gap + liq_factor) * fx_trend

    # 7. Final stability: EMA smoothing with tighter clipping than previous
    # clipping threshold improved to distinguish extreme performers without saturating
    final_factor = EMA(ZSCORE(raw_signal), 15)
    return final_factor.clip(-2.5, 2.5)