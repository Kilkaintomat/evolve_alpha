from __future__ import annotations
import numpy as np
import pandas as pd
from helper import EMA, RANK, TS_SUM, TS_STD, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for cross-sectional operations; using past-only data.
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    prev_c = SHIFT(c, 1)

    # 1. Microstructure pressure: (close-vwap) divergence.
    # Captures price deviation from volume-weighted fair value over 1d.
    pressure = (c - vwap) / (c + 1e-9)

    # 2. Overnight gap: (open/prev_close - 1) normalized by recent volatility.
    # Captures information diffusion overnight; volatility-normalization keeps signal stable.
    gap = (o / prev_c) - 1
    vol_norm = TS_STD(ret, 20) + 1e-9
    norm_gap = gap / vol_norm

    # 3. Abnormal volume: identify liquidity shocks relative to 60d mean.
    avg_vol = TS_SUM(vol, 60) / 60
    abnormal_vol = vol / (avg_vol + 1e-9)

    # 4. Volume-weighted return trend: 40d window to capture medium-term direction.
    vw_ret = EMA(ret * vol, 40) / (EMA(vol, 40) + 1e-9)

    # 5. Cross-sectional RANK normalization (instead of ZSCORE) to clip outliers and improve stability.
    r_pressure = RANK(pressure)
    r_gap = RANK(norm_gap)
    r_vw_ret = RANK(vw_ret * abnormal_vol)

    # 6. Combined alpha mechanism: blend mean-reversion, gap, and volume-weighted momentum.
    factor = -r_pressure + r_gap + r_vw_ret

    # 7. Final smoothing (EMA 60) to reduce signal churn/turnover penalty.
    # Longer window (60) forces reliance on persistent alpha and reduces cost of trading.
    return EMA(factor, 60)