from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core series for cross-sectional calculation
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Lead-Lag alpha: Capture sensitivity to the market index using 60-day correlation
    # This identifies stocks lagging or leading the market, useful for alpha extraction
    lead_lag = TS_CORR(ret, mkt, 60)

    # 2. Mean Reversion component: 5-day return reversal signals exhaustion
    # Replacing high-churn overnight gaps with a stable 5-day trend filter
    mr_signal = -1.0 * (ret.rolling(5).mean())

    # 3. Smoothed Amihud Liquidity Penalty
    # Use 20-day mean to reduce noise in liquidity metric, decreasing overall signal turnover
    amihud = TS_MEAN(ret.abs() / (val + 1e-6), 20)

    # 4. Composite construction: combine components multiplicatively to diversify alpha source
    # RANK ensures cross-sectional stability and neutralizes scale differences
    raw_signal = RANK(lead_lag) + RANK(mr_signal) - RANK(amihud)

    # 5. Temporal smoothing: EMA(20) provides a balance between reactivity and stability
    # This helps keep annual turnover closer to target and improves rank autocorrelation
    return EMA(ZSCORE(raw_signal), 20)