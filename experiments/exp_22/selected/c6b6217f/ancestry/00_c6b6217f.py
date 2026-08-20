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
    # Exogenous macro data: USDRUB
    fx = panel['usdrub'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Trend Quality: Reduced lookback to 21 days for regime sensitivity
    # Parkinson vol captures intraday range as a proxy for idiosyncratic noise
    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_dampener = EMA(parkinson, 21).replace(0, np.nan)
    mom = (c - c.shift(21)) / (c.shift(21).replace(0, np.nan))
    trend_quality = RANK(mom) / (vol_dampener + 1e-9)

    # 2. Sentiment: Split into overnight gap and intraday reversal
    # Overnight: (Open/PrevClose) - 1. Intraday: (Close/Open) - 1.
    gap = RANK((o / prev_c) - 1.0)
    rev = -RANK((c / o) - 1.0)

    # 3. Macro Regime: USDRUB sensitivity
    # Use rank of recent FX change to capture macro-regime influence
    fx_change = RANK(fx.pct_change(30))

    # 4. Liquidity/Volume conviction:
    # Log-volume ratio to dampen signal churn.
    log_vol = np.log1p(v)
    rel_vol = log_vol / EMA(log_vol, 60).replace(0, np.nan)

    # 5. Composite Signal:
    # Combine trend, sentiment, FX influence, and volume conviction.
    # Aggregating via Rank ensures bounded distribution.
    raw_signal = RANK(trend_quality) + gap + rev + fx_change + RANK(rel_vol)

    # 6. Final smoothing: Increased window from 8 to 30 to improve persistence
    # DECAYLINEAR enforces signal sustainability while minimizing turnover regularizer impact.
    return RANK(DECAYLINEAR(raw_signal, 30))