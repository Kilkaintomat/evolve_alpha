from __future__ import annotations
import numpy as np
import pandas as pd
from helper import TS_SUM, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack required market context
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    v = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Volume Pressure: Ratio of volume on up-moves vs down-moves
    pressure = TS_SUM(v.where(c > prev_c, 0.0), 20) / (TS_SUM(v.where(c <= prev_c, 0.0), 20) + 1e-9)

    # 2. Overnight Information: Capture gap-based momentum
    gap = (o - prev_c) / (prev_c + 1e-9)

    # 3. Volatility Normalization: Use Parkinson range for robust scaling
    parkinson = (h / l).rolling(20).apply(lambda x: (np.log(x)**2).mean()**0.5)

    # Combine the mechanisms
    raw_signal = (pressure * (1.0 + gap)) / (parkinson.replace(0, 1e-9))

    # 4. Beta-Residualization: Ensure signal is idiosyncratic (stock-specific)
    beta = REGBETA(ret, mkt_ret, 60)
    residual_signal = raw_signal - beta.shift(1) * RANK(mkt_ret)

    # Return cross-sectional rank of the residualized signal
    return RANK(residual_signal)