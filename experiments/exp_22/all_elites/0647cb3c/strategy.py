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
    usdrub = panel['usdrub'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Macro-regime context: Ruble volatility dampener
    # USDRUB changes impact MOEX significantly, used as a signal modulator
    rub_ret = (usdrub / usdrub.shift(1)) - 1.0
    macro_factor = RANK(rub_ret.abs())

    # 2. Trend Quality: 21-day Parkinson vol normalized by long-term average
    # Parkinson vol captures intraday range as a proxy for risk
    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_dampener = EMA(parkinson, 21) / (EMA(parkinson, 252) + 1e-9)
    mom = (c - c.shift(21)) / (c.shift(21).replace(0, np.nan))
    trend_quality = RANK(mom) / (vol_dampener + 1e-9)

    # 3. Sentiment: Gap and intraday reversal, rank-standardized for consistency
    gap = RANK((o / prev_c) - 1.0)
    intraday_rev = -RANK((c / o) - 1.0)

    # 4. Liquidity: Log-volume conviction
    log_vol = np.log1p(v)
    rel_vol = RANK(log_vol / EMA(log_vol, 60))

    # 5. Composite Signal: Rank-normalized aggregation
    # Added macro context to stabilize signal during currency regime shifts
    raw_signal = RANK(trend_quality) + gap + intraday_rev + rel_vol - macro_factor

    # 6. Final smoothing: Increased decay to 60 to reduce churn and transaction costs
    # DECAYLINEAR enforces signal persistence; higher window boosts fitness regularizer
    return RANK(DECAYLINEAR(raw_signal, 60))