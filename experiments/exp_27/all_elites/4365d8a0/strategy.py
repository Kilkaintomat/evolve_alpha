from __future__ import annotations
import pandas as pd
from helper import RANK, SHIFT, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    """
    Mechanism: Overnight Gap Reversal conditioned on volatility and market regime.
    We measure the information-heavy overnight gap normalized by recent intraday volatility.
    The signal is suppressed during high-volatility regimes to avoid noise.
    """
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Overnight gap: (Open - Prev Close) / Prev Close
    prev_c = SHIFT(c, 1)
    gap = (o - prev_c) / prev_c

    # 2. Volatility normalization: Daily range (High-Low) / Close
    # Use 20-day mean of range to normalize gap influence
    daily_range = (h - l) / c
    vol_norm = TS_MEAN(daily_range, 20).clip(lower=1e-4)

    # 3. Gap signal adjustment: Normalize gap by volatility and include market return
    # If market is trending, gap mean reversion is stronger in the opposite direction
    # We decay the signal over 60 days to reduce turnover and filter noise
    raw_signal = (gap / vol_norm) * (1 - mkt_ret)
    smoothed_signal = DECAYLINEAR(raw_signal, 60)

    # 4. RANK the signal for cross-sectional consistency
    # Inversion -1 captures the mean-reversion characteristic of gaps
    return -1 * RANK(smoothed_signal)