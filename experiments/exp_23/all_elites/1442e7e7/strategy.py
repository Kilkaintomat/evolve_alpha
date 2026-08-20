from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, TS_MEAN, ZSCORE, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data from the panel to wide format
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')

    # 1. Capture intra-day liquidity pressure using normalized price position
    # (c-l)/(h-l+1e-6) highlights where the price settled relative to the range
    range_denom = (h - l) + 1e-6
    price_pos = (c - l) / range_denom

    # 2. Condition on relative volume to identify liquidity-driven imbalances
    # v_rel highlights volume surges which often precede price trend reversals or persistence
    v_mean = TS_MEAN(v, 20)
    v_rel = v / (v_mean + 1e-6)
    signal = price_pos * v_rel

    # 3. Macro regime conditioning: binary filter on USDRUB trend (20d)
    # We only take positions consistent with the recent FX path to reduce noise in non-trending regimes
    usd_change = usd - usd.shift(20)
    regime_filter = (usd_change > 0).astype(float) - (usd_change < 0).astype(float)

    # 4. Smooth signal over 20 days to reduce turnover and align with persistence
    smoothed_signal = DECAYLINEAR(signal * regime_filter, 20)

    # 5. Apply cross-sectional ZSCORE to ensure factor is robust and neutral
    # This forces the signal to be relative rather than absolute
    return ZSCORE(smoothed_signal)