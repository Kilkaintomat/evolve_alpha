from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction for alpha construction
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Beta-Neutral Alpha Component
    # Using 60-day window to strip market exposure from idiosyncratic returns
    beta = REGBETA(ret, mkt, 60)
    res_ret = ret - beta.shift(1) * mkt

    # 2. Overnight vs Intraday Spread Mechanism
    # Captures microstructure information asymmetry as per parent lineage
    overnight = (o - prev_c) / (prev_c + 1e-9)
    intraday = (c - o) / (o + 1e-9)
    spread = ZSCORE(overnight - intraday)

    # 3. Volume-Weighted Microstructure VWAP Divergence
    # Filtered by abnormal volume to focus on institutional activity
    abnormal_vol = v / (TS_MEAN(v, 20) + 1e-9)
    pressure = ZSCORE((c - vw) / (c + 1e-9)) * abnormal_vol

    # 4. Multi-Component Alpha Assembly
    # Combine idiosyncratic residual return, spread, and weighted pressure
    raw_signal = (0.4 * ZSCORE(res_ret) + 0.3 * spread + 0.3 * pressure)

    # 5. Volatility Scaling (Risk Tuning)
    # Divide by trailing volatility to penalize high-volatility regimes (Martin ratio improvement)
    vol_adj = raw_signal / (TS_STD(ret, 20) + 1e-9)

    # 6. Improved Recursive Smoothing for Signal Agility
    # Reduced windows (10, 40) compared to parent to improve IC decay horizon
    smoothed = EMA(EMA(vol_adj, 10), 40)

    # 7. Final Ranking
    # Cross-sectional ordering for the long-only book harness
    return RANK(smoothed)