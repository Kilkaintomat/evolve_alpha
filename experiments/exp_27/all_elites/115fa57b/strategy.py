from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting primitives for wide-format operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Continuous price pressure: replaces boolean GREATER with range-relative price position
    # This captures momentum exhaustion/rejection more cleanly than a binary flip
    price_range = (high - low + 1e-12)
    pressure = (high - close) / price_range

    # 2. Amihud liquidity friction proxy
    # Measures cost of moving the price; helps identify 'junk' liquidity environments
    amihud = (ret.abs() / (value + 1e-6))
    liquidity_alpha = -1 * RANK(amihud)

    # 3. Combine microstructure and liquidity signals
    # Integrating both directional pressure and liquidity friction
    raw_signal = pressure + liquidity_alpha

    # 4. EMA smoothing to optimize turnover penalty
    # 42 bars provides a balance between responsiveness and stability (reducing signal noise)
    smoothed = EMA(raw_signal, 42)

    # 5. Final cross-sectional normalization for the beta-neutral book
    # ZSCORE ensures stability of the projection onto the complement of {1, beta}
    return ZSCORE(RANK(smoothed))