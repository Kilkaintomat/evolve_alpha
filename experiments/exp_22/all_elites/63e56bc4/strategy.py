from __future__ import annotations
import pandas as pd
from helper import TS_STD
from seed_pools.ops import SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking necessary fields for cross-sectional calculation
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    r = panel['ret'].unstack('secid')
    # Calculate raw microstructure divergence: how far the close is from the vwap
    # This signal captures potential overreaction or liquidity-induced mispricing
    divergence = (c - v) / c
    # Normalize by trailing volatility to manage risk-adjusted signal magnitude
    # TS_STD is used on returns to capture the local regime of volatility
    vol = TS_STD(r, 20)
    # Compute the final alpha factor
    # We flip the sign implicitly by looking for mean reversion (divergence from VWAP)
    # Divergence is normalized by volatility and negated to initiate a reversal signal
    factor = -divergence / (vol + 1e-9)
    # Return the wide factor (begin x secid) for the harness
    return factor