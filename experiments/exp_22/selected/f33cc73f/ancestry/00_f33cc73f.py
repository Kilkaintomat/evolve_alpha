from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Residual Momentum: Stable 126-day window for idiosyncratic alpha
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))

    # 2. Liquidity Anomaly: 5-day Corwin-Schultz spread proxy to penalize illiquid names
    # High spreads indicate microstructure friction and potential underperformance
    hl_ratio = (np.log(h / l.replace(0, 1e-9)) ** 2) / (4.0 * np.log(2.0))
    cs_signal = RANK(EMA(hl_ratio, 5))

    # 3. Volume Trend: Institutional flow capture via 126-day baseline
    vol_trend = RANK(vol / TS_MEAN(vol, 126).replace(0, 1e-9))

    # 4. Volatility Scaling: Parkinson range dampener
    park = (np.log(h / l.replace(0, 1e-9)) ** 2) / (4.0 * np.log(2.0))
    vol_dampener = RANK(EMA(park, 60) / (EMA(park, 252) + 1e-9))

    # 5. Composite construction: Rank-based ensemble to ensure robustness
    # Averaging ranks reduces the impact of outliers and ensures independent contribution
    raw_signal = (trend_signal + vol_trend - cs_signal) / 3.0
    
    # Apply volatility dampener to focus on lower-variance, higher-quality signals
    final_signal = raw_signal / (vol_dampener + 0.5)

    # Final ranking for cross-sectional stability
    return RANK(final_signal)