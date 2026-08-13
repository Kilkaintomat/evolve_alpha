from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_STD, REGBETA, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vectorization
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Residual Momentum: Use 120d decay-linear to capture idiosyncratic trends
    # Lengthening window to 120d reduces noise capture and stabilizes turnover
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = DECAYLINEAR(res_ret, 120) / (TS_STD(res_ret, 60) + 1e-9)

    # 2. Overnight Gap: Captures idiosyncratic sentiment impact
    # Rank-transformed to reduce outlier sensitivity
    gap = RANK((o / c_prev) - 1.0)

    # 3. Path Quality Filter: Using Parkinson Range to penalize tail-risk regimes
    # Parkinson range is a more robust vol proxy than simple return std
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    path_quality = 1.0 - TS_RANK(park, 60)

    # 4. Composite: Merge trend and gap, modulated by path quality
    # Weights adjusted to emphasize trend persistence (0.6) and gap (0.4)
    raw_signal = (0.6 * RANK(trend) + 0.4 * gap) * path_quality

    # 5. Final Ranking: Damped normalization ensures robust cross-sectional ordering
    # RANK() here acts as a stabilizer for the composite signal
    return RANK(raw_signal)