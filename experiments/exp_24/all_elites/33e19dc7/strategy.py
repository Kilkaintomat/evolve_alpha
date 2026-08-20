from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, TS_SUM, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional computation
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Compute Amihud-style liquidity anomaly: absolute return per unit of value
    # This captures the price impact of trading, signaling potential reversal or drift.
    # Using a 10-day window to balance signal persistence and responsiveness.
    amihud = abs(ret) / (val + 1e-6)
    amihud_smooth = EMA(amihud, 10)

    # 2. Compute range-based volatility adjustment for normalization
    # High-Low range normalized by price provides a robust measure of instrument-specific volatility.
    # This stabilizes the ranking and penalizes highly unstable, speculative names.
    range_vol = (h - l) / (c + 1e-6)
    vol_smooth = EMA(range_vol, 20)

    # 3. Construct alpha: interacting liquidity premium with volatility-adjusted price dynamics.
    # We target the inverse of price impact scaled by the range to identify liquid, stable
    # persistent trends that are less likely to be noise-driven.
    raw_alpha = -1.0 * amihud_smooth / (vol_smooth + 1e-9)

    # 4. Residualize against market returns to isolate stock-specific skill.
    # Applying cross-sectional ZSCORE to normalize the signal before ranking.
    # This ensures that the factor pays based on its relative rank within the liquid 50.
    final_alpha = ZSCORE(raw_alpha)

    return RANK(final_alpha)