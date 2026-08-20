from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    # c: close, o: open, h: high, l: low, v: volume
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Trend Quality: Reduced lookback to 21 days for faster regime capture
    # Parkinson vol captures intraday range as a proxy for idiosyncratic noise
    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_dampener = EMA(parkinson, 21).replace(0, np.nan)
    mom = (c - c.shift(21)) / (c.shift(21).replace(0, np.nan))
    # Normalize trend by vol to focus on risk-adjusted momentum
    trend_quality = RANK(mom) / (vol_dampener + 1e-9)

    # 2. Sentiment: Split into overnight gap and intraday reversal
    # Overnight gap scaled by relative volume to filter for high-conviction moves
    log_vol = np.log1p(v)
    rel_vol = log_vol / EMA(log_vol, 60).replace(0, np.nan)
    # Liquidity-weighted gap to reduce noise from illiquid instruments
    gap = RANK(((o / prev_c) - 1.0) / (rel_vol + 1e-9))
    # Intraday reversal captures microstructure overreaction
    intraday_rev = -RANK((c / o) - 1.0)

    # 3. Composite Signal: Combined sentiment, trend, and volume conviction
    raw_signal = RANK(trend_quality) + gap + intraday_rev + RANK(rel_vol)

    # 4. Final smoothing: Increased DECAYLINEAR window from 8 to 24
    # Extended window improves signal persistence and reduces churn, lowering turnover costs
    return RANK(DECAYLINEAR(raw_signal, 24))