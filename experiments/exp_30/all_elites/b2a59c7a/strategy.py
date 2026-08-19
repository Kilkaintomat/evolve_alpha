from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    c_prev = SHIFT(c, 1)

    # 1. Overnight gap return (prev close to open)
    # Captures overnight news/sentiment gaps, which are distinct from intraday momentum
    overnight_ret = (o / c_prev) - 1

    # 2. Intraday return (open to close)
    # Measures intraday price action, typically subject to mean reversion
    intraday_ret = (c / o) - 1

    # 3. Liquidity pressure (volume-weighted VWAP-close divergence)
    # Institutional pressure is signaled by the price deviating from the VWAP
    # We weight this by relative volume to isolate high-conviction liquidity taking
    avg_vol = TS_MEAN(vol, 60)
    rel_vol = vol / (avg_vol + 1e-9)
    pressure = ((c / v) - 1) * rel_vol

    # Combine components: target negative correlation to capture mean-reversion
    # Sign is negative as mean-reversion is the intended anomaly
    raw_alpha = - (overnight_ret + intraday_ret + pressure)

    # 4. Low-pass filter for signal persistence
    # DECAYLINEAR(90) reduces signal churn significantly compared to 20-bar variants
    smoothed_alpha = DECAYLINEAR(raw_alpha, 90)

    # 5. Final cross-sectional normalization for stable cross-sectional ranking
    return ZSCORE(smoothed_alpha)