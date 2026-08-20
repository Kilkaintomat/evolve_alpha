from __future__ import annotations
import pandas as pd
from helper import REGBETA, DECAYLINEAR, RANK, TS_MAX, TS_MIN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Distance to rolling 252-day high (replaces pure residual momentum to lower style correlation)
    # Normalizing by high creates a robust signal for trend exhaustion vs continuation
    roll_max = TS_MAX(high, 252)
    dist_to_high = (adj_c - roll_max) / (roll_max + 1e-9)

    # 2. Intraday gap reversal
    # Captures overnight mean reversion, adding diversity to standard momentum
    gap = (open_p / close.shift(1)) - 1
    gap_signal = -1.0 * gap

    # 3. Volatility damping via Parkinson range
    # Filters out unstable price discovery periods, improving signal robustness
    parkinson = (TS_MAX(high, 20) / (TS_MIN(low, 20) + 1e-9))
    vol_damp = 1.0 / (parkinson + 0.1)

    # 4. Amihud Liquidity Factor
    # Cross-sectional Amihud illiquidity measure to favor more liquid, accessible names
    amihud = abs(ret) / (value + 1e-6)
    liq_factor = RANK(amihud)

    # 5. Combined Signal
    # Merges trend-distance and gap reversal, damped by vol and liquidity
    raw_signal = (dist_to_high + gap_signal) * vol_damp * liq_factor

    # 6. Optimized smoothing
    # Reduced window to 30 to improve signal responsiveness and recency performance
    final_signal = DECAYLINEAR(raw_signal, 30)

    # 7. Final cross-sectional ranking
    return RANK(final_signal)