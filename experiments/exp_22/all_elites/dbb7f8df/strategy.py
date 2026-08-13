from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking key metrics for cross-sectional analysis
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Residual Trend Component: Beta-neutral momentum
    # Using 60-day window for stability consistent with Parent 1
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = EMA(res_ret, 60)

    # 2. Price-Volume Interaction: Intraday VWAP pressure
    # Captures exhaustion: price significantly above vwap is often mean-reverting
    vwap_pressure = (c / vwap.replace(0, 1e-9)) - 1.0

    # 3. Volatility-of-Volatility Filter: Risk-Management Gate
    # Filter out names with unstable risk regimes (high volatility of volatility)
    # This directly addresses historical martin_recency issues
    daily_vol = TS_STD(ret, 20)
    vov = TS_STD(daily_vol, 60)

    # 4. Liquidity-Weighted Conviction
    # Normalize by relative turnover to isolate high-conviction participation
    adv = TS_MEAN(vol, 60)
    rel_vol = vol / adv.replace(0, 1e-9)

    # 5. Composite Construction
    # Combine trend and pressure, filtered by relative volume and stability gate
    raw_signal = (RANK(trend) * 0.5 + RANK(vwap_pressure) * -0.5) * RANK(rel_vol) / (vov.fillna(method='ffill') + 1e-9)

    # 6. Final Ranking: Aggregate into final alpha score
    # Using RANK to ensure stable cross-sectional cross-section
    return RANK(raw_signal)