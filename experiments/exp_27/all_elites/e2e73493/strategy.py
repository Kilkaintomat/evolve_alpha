from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives
    open_p = panel['open'].unstack('secid')
    close = panel['close'].unstack('secid')
    prev_close = close.shift(1)
    vol = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Macro-conditioning: Extract Brent trend to modulate signal sign
    # This differentiates the factor from pure momentum clones.
    brent_trend = (brent / brent.shift(60)) - 1
    macro_mod = np.sign(brent_trend)

    # 2. Decomposition: Capture overnight sentiment vs intraday strength
    gap = (open_p / prev_close) - 1
    intraday = (close / open_p) - 1

    # 3. Microstructure: Normalized range-based volatility
    # Extended window to 60 bars for persistence and stability
    range_vol = np.log(high / low)**2
    spread = range_vol.rolling(60).mean()

    # 4. Liquidity weighting: Scale by relative volume to focus on high-conviction institutional moves
    rel_vol = vol / vol.rolling(60).mean()

    # 5. Composite Alpha with macro-modulation
    # Interaction between gap and intraday dampened by volatility and signed by macro-regime
    raw_signal = (gap + intraday) * rel_vol / (spread + 1e-6) * macro_mod

    # 6. Smoothing: Increase to 90-bar DECAYLINEAR for low-churn persistence
    smoothed = DECAYLINEAR(raw_signal, 90)

    # 7. Final ranking for beta-neutral projection stability
    return RANK(smoothed)