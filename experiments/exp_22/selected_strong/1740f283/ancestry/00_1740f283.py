from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Residual Momentum: Stable 252-day window for long-term idiosyncratic alpha
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))

    # 2. Liquidity Anomaly: 20-day Corwin-Schultz spread proxy to penalize illiquid names
    # Using a 20-day window to smooth microstructure friction estimations
    hl_ratio = (np.log(h / l.replace(0, 1e-9)) ** 2) / (4.0 * np.log(2.0))
    cs_signal = RANK(EMA(hl_ratio, 20))

    # 3. Volume Trend: Institutional flow capture via 252-day baseline
    vol_trend = RANK(vol / TS_MEAN(vol, 252).replace(0, 1e-9))

    # 4. Macro-Interaction: USDRUB trend influence
    # Interaction term to capture regime-dependent risk premia
    usd_trend = RANK((usdrub / usdrub.shift(60)) - 1.0)

    # 5. Composite construction: Rank-based ensemble to ensure robustness
    # Averaging ranks reduces the impact of outliers and ensures independent contribution
    raw_signal = (trend_signal + vol_trend - cs_signal + 0.5 * usd_trend) / 3.5
    
    # Final ranking for cross-sectional stability
    return RANK(raw_signal)