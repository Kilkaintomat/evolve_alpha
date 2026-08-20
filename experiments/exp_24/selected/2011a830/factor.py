from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data into cross-sectional format
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Idiosyncratic Alpha: Calculate residual returns to ensure market-neutral alpha.
    # Beta is estimated over 250 days to capture stable structural relationships.
    beta = REGBETA(ret, mkt, 250)
    resid = ret - beta.shift(1) * mkt

    # 2. Microstructure Signal: Intraday pressure (divergence between close and range mid) 
    # and Overnight Gap (Open/Prior-Close). 
    # This combination captures both intraday and institutional overnight mean reversion.
    mid = (h + lo) / 2
    pressure = (c - mid) / (h - lo + 1e-9)
    gap = (o / c.shift(1)) - 1

    # 3. Liquidity Adjustment: Use RANKed Amihud proxy (Abs Ret / Value) for robustness.
    # This identifies structural liquidity anomalies rather than transient trading volume.
    amihud = RANK(abs(ret) / (v + 1e-9))

    # 4. Combine Signals: Blend residual performance, pressure, and gap returns.
    # Normalize by the rank-based liquidity proxy to suppress noisy low-liquidity signals.
    raw_signal = (RANK(resid) + pressure + gap) * (1.0 - 0.5 * amihud)

    # 5. Temporal Smoothing: Apply EMA(60) to reduce signal churn.
    # This length was chosen to balance alpha decay with the turnover regularizer penalty.
    smoothed_signal = EMA(raw_signal, 60)

    # 6. Final Ranking: Return cross-sectional ranks for stable, non-parametric signal.
    return RANK(smoothed_signal)