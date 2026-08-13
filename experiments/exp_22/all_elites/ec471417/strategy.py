from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, TS_MEAN, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Macro Regime: 126-day Brent trend helps capture large-scale macro shifts
    brent_trend = (brent - brent.shift(126)) / (brent.shift(126) + 1e-9)
    macro_regime = np.sign(brent_trend)

    # 2. Microstructure: Parkinson Range for robust intraday liquidity stress
    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    risk_factor = DECAYLINEAR(parkinson, 60)

    # 3. Momentum: 126-day trend for slower, more persistent signals
    mom = (c - c.shift(126)) / (c.shift(126) + 1e-9)

    # 4. Volume: DECAYLINEAR for recent abnormal volume intensity
    rel_vol = v / (DECAYLINEAR(v, 60) + 1e-9)

    # 5. Composite signal synthesis
    # Rank components individually before aggregation to equalize variance
    # Macro-conditioned momentum scaled by liquidity stress and relative volume
    signal = RANK(mom) * macro_regime * RANK(rel_vol) / (RANK(risk_factor) + 1e-9)

    # Final cross-sectional rank for stable output
    return RANK(signal)