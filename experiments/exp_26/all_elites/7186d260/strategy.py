from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Overnight vs Intraday Decomposition
    # Capture informational gaps (overnight) and session-based momentum (intraday)
    overnight = np.log(o / prev_c)
    intraday = np.log(c / o)

    # 2. Volume-Price Conviction
    # Use turnover correlation to ensure signals are backed by institutional participation
    conviction = CORR(ret, v, 20)

    # 3. Microstructure Pressure
    # Price-VWAP divergence acts as a mean-reverting signal
    pressure = -(c - vwap) / (c + 1e-9)

    # 4. Signal Synthesis
    # Blend components using ZSCORE to maintain cross-sectional distribution balance.
    # Using conviction to weight the persistence of gap and intraday signals.
    raw_alpha = ZSCORE(overnight * conviction) + ZSCORE(intraday * conviction) + ZSCORE(pressure)

    # 5. Temporal Smoothing
    # Use 10-bar DECAYLINEAR to lower IC decay while keeping turnover management.
    # This replaces the overly rigid EMA(60) from previous iterations.
    smoothed = DECAYLINEAR(raw_alpha, 10)

    # 6. Final Ranking
    # Output rank-normalized values to ensure a stable cross-section for the beta-neutral book.
    return RANK(smoothed)