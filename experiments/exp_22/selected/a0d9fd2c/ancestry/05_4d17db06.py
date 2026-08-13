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

    # 1. Trend Quality: Reduced lookback to 21 days (from 126) for faster regime capture
    # Parkinson vol captures intraday range as a proxy for idiosyncratic noise
    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_dampener = EMA(parkinson, 21).replace(0, np.nan)
    mom = (c - c.shift(21)) / (c.shift(21).replace(0, np.nan))
    trend_quality = RANK(mom) / (vol_dampener + 1e-9)

    # 2. Sentiment: Split into overnight gap and intraday reversal to capture microstructure friction
    # Overnight: (Open/PrevClose) - 1. Intraday: (Close/Open) - 1. Negatively rank intraday for reversal.
    gap = RANK((o / prev_c) - 1.0)
    intraday_rev = -RANK((c / o) - 1.0)

    # 3. Liquidity/Volume conviction:
    # Using EMA volatility of log-volume to dampen signal churn.
    log_vol = np.log1p(v)
    rel_vol = log_vol / EMA(log_vol, 60).replace(0, np.nan)

    # 4. Composite Signal:
    # Combination of trend, sentiment components, and volume conviction.
    # Using RANK ensures bounded distribution for additive interaction.
    raw_signal = RANK(trend_quality) + gap + intraday_rev + RANK(rel_vol)

    # 5. Final smoothing: Reduced window from 20 to 8 to improve responsiveness
    # DECAYLINEAR enforces signal persistence while minimizing churn.
    return RANK(DECAYLINEAR(raw_signal, 8))