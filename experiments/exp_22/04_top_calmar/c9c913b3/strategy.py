from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    # c: close, o: open, h: high, l: low, v: volume
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Momentum: 126-day trend persistence metric,
    # normalized by past price to maintain stationarity.
    mom = (c - c.shift(126)) / (c.shift(126).replace(0, np.nan))

    # 2. Overnight sentiment: gap return as a signal of overnight microstructure friction
    # RANKed to normalize against cross-sectional outliers.
    gap = RANK((o / prev_c) - 1.0)

    # 3. Liquidity/Volume conviction:
    # Using EMA volatility of log-volume to dampen signal churn instead of raw Parkinson range.
    log_vol = np.log1p(v)
    vol_dampener = EMA(log_vol, 60)
    rel_vol = log_vol / (vol_dampener.replace(0, np.nan))

    # 4. Composite Signal:
    # Multiplicative interaction between established trend, gap sentiment, and volume conviction.
    # Using RANK before combination ensures bounded signal distribution.
    raw_signal = RANK(mom) * gap * RANK(rel_vol)

    # 5. Final smoothing:
    # Applying DECAYLINEAR to enforce signal persistence and minimize daily churn,
    # directly improving turnover-regularized fitness.
    return RANK(DECAYLINEAR(raw_signal, 30))