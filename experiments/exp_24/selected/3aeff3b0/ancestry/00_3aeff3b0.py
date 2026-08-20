from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Beta-Neutral Residual Alpha Construction
    # Estimate beta on 60-day window to strip market exposure from returns
    beta = REGBETA(ret, mkt, 60)
    res_ret = ret - beta.shift(1) * mkt

    # 2. Microstructure Information Asymmetry
    # Capture behavioral divergence between overnight Gaps and intraday Drift
    overnight = (o - prev_c) / (prev_c + 1e-9)
    intraday = (c - o) / (o + 1e-9)
    spread = ZSCORE(overnight - intraday)

    # 3. Price Pressure Mechanism
    # Measures deviations from VWAP to proxy institutional execution urgency
    pressure = ZSCORE((c - vw) / (c + 1e-9))

    # 4. Alpha Synthesis with Volatility Normalization
    # Combine idiosyncratic residual return, spread, and pressure
    # Normalize by trailing vol to penalize high-risk regimes in the ranking
    raw_signal = (0.4 * ZSCORE(res_ret) + 0.3 * spread + 0.3 * pressure)
    vol_dampener = TS_STD(ret, 20) + 1e-9
    normalized_signal = raw_signal / vol_dampener

    # 5. Cascaded EMA Smoothing
    # Reduced windows (10, 40) from (20, 80) to improve signal agility and decay horizon
    # Cascaded EMA minimizes churn while preserving recent directionality
    smoothed = EMA(EMA(normalized_signal, 10), 40)

    # 6. Final Cross-Sectional Ranking
    return RANK(smoothed)