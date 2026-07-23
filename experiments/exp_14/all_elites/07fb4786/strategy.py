"""Guided Evolution: Trend-conditioned Volume Flow Accumulation.

This factor combines the directional flow logic of OBV with the long-horizon attention
surge. It resolves raw volume scaling issues by tracking ruble-value surges,
conditions the flow on a robust 10-day price trend sign, and applies a slow 42-day
decay filter to control turnover and capture the medium-term accumulation premium.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, SIGN, DELTA, DECAYLINEAR, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract inputs avoiding future look-ahead
    px = panel["adj_close"].unstack("secid")          # adjusted closes for trends
    val = panel["value"].unstack("secid")              # ruble value turnover

    # 2. Ruble-denominated surge proxy: short-term activity to medium-term baseline
    # Stabilizes raw value spikes and captures relative attention surges
    val_surge = TS_MEAN(val, 5) / TS_MEAN(val, 63)

    # 3. Trend classifier: positive if asset is in a 10-day upward trajectory
    # Prevents ranking high-volume panic selloffs alongside accumulation periods
    trend_sign = SIGN(DELTA(px, 10))

    # 4. Combine trend-conditioning with the attention surge
    # Positive surge if price goes up, negative if it collapses
    signed_surge = trend_sign * val_surge

    # 5. Slow down signal transition to reduce turnover costs
    # Applying a 42-day linear decay filter significantly dampens high-frequency churn
    smoothed_factor = DECAYLINEAR(signed_surge, 42)

    # 6. Rank cross-sectionally to obtain balanced long weights
    return RANK(smoothed_factor)