from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    # c: close, o: open, h: high, l: low, v: volume
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Slow decay momentum: 126-day window to reduce turnover
    # Captures long-term trend persistence while dampening noise
    mom = (c - c.shift(126)) / (c.shift(126) + 1e-9)

    # 2. Parkinson range volatility (126-day average)
    # Measures microstructure stress more robustly than return-based standard deviation
    parkinson = (np.log(h / l) ** 2) / (4 * np.log(2))
    vol_park = TS_MEAN(parkinson, 126) ** 0.5

    # 3. Overnight sentiment component: gap return
    # Captures overnight sentiment independent of daytime momentum
    gap = (o / prev_c) - 1.0

    # 4. Volume conviction: DECAYLINEAR to prioritize recent anomalies
    # Helps isolate high-conviction moves in the trend
    rel_vol = v / (DECAYLINEAR(v, 60) + 1e-9)

    # 5. Composite signal: Momentum * Gap * Volume / Volatility
    # Multiplicative structure ensures signal strength requires both trend and volume conviction
    # Volatility normalization keeps the factor scale cross-sectionally stable
    raw_signal = (mom * gap * rel_vol) / (vol_park + 1e-9)

    # Final cross-sectional ranking to standardize for the long-only book
    # RANK() creates the target ordering for the simulator
    return RANK(raw_signal)