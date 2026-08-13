from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    # c: close, o: open, h: high, l: low, v: volume
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Trend Quality: 126-day momentum dampened by Parkinson volatility
    # Parkinson vol captures intraday range as a proxy for idiosyncratic noise
    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_dampener = EMA(parkinson, 21).replace(0, np.nan)
    mom = (c - c.shift(126)) / (c.shift(126).replace(0, np.nan))
    trend_quality = RANK(mom) / (vol_dampener + 1e-9)

    # 2. Overnight sentiment: gap return as a signal of overnight microstructure friction
    # RANKed to normalize against cross-sectional outliers.
    gap = RANK((o / prev_c) - 1.0)

    # 3. Liquidity/Volume conviction:
    # Using EMA volatility of log-volume to dampen signal churn.
    log_vol = np.log1p(v)
    rel_vol = log_vol / EMA(log_vol, 60).replace(0, np.nan)

    # 4. Composite Signal:
    # Combination of trend persistence, overnight gaps, and volume conviction.
    # Using RANK before combination ensures bounded signal distribution for additive interaction.
    raw_signal = RANK(trend_quality) + gap + RANK(rel_vol)

    # 5. Final smoothing:
    # Applying DECAYLINEAR to enforce signal persistence and minimize daily churn.
    # Window reduced from 30 to 20 to improve signal responsiveness.
    return RANK(DECAYLINEAR(raw_signal, 20))