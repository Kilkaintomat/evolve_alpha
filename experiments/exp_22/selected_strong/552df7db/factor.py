from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Residual Momentum: Stable 180-day window for idiosyncratic alpha capture
    # Increased window to reduce signal sensitivity to noise and lower turnover.
    beta = REGBETA(ret, mkt_ret, 180).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = EMA(res_ret, 180) / (TS_STD(res_ret, 180) + 1e-9)

    # 2. Liquidity Anomaly: 20-day Corwin-Schultz spread proxy to penalize illiquid names
    # Using a 20d window provides a more stable liquidity estimate than 5d.
    hl_ratio = (np.log(h / l.replace(0, 1e-9)) ** 2) / (4.0 * np.log(2.0))
    cs_signal = EMA(hl_ratio, 20)

    # 3. Volume Trend: Institutional flow capture via 180-day baseline
    # Matching volume trend lookback to momentum lookback for consistency.
    vol_trend = vol / TS_MEAN(vol, 180).replace(0, 1e-9)

    # 4. Volatility Scaling: Simple cross-sectional volatility inverse-weighting
    # Replaced noisy Parkinson dampener with inverse TS_STD to stabilize rankings.
    vol_filter = 1.0 / (TS_STD(ret, 60) + 1e-9)

    # 5. Composite construction: Ensemble of ranked components
    # Averaging ranks ensures independent contribution and robustness to outliers.
    raw_signal = RANK(trend_signal) + RANK(vol_trend) - RANK(cs_signal)
    
    # Final signal is scaled by inverse cross-sectional volatility to dampen regime noise
    final_signal = raw_signal * vol_filter

    # Final ranking for cross-sectional stability
    return RANK(final_signal)