from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, SCALE, TS_ARGMAX, REGBETA, DECAYLINEAR
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    rng = (h - lo).replace(0.0, np.nan)
    x = (((c - lo) - (h - c)) / rng) * v
    # Use 60-day window for structural trend stability
    part = 2.0 * SCALE(RANK(x)) - SCALE(RANK(60 - TS_ARGMAX(c, 60)))
    raw_signal = 0.0 - part
    # Beta-neutralize to isolate stock-specific skill
    # Estimate beta over 250 days
    beta = REGBETA(raw_signal, mkt, 250)
    resid_signal = raw_signal - beta.shift(1) * mkt
    # Apply decay to smooth factor path and reduce turnover
    smoothed_signal = DECAYLINEAR(resid_signal, 20)
    return RANK(smoothed_signal)