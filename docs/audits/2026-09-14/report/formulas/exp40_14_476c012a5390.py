from __future__ import annotations
import pandas as pd
from helper import SHIFT, ZSCORE, RANK, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for calculation
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Calculate price midpoint for directional movement
    # Using a 5-bar window to capture faster intraday momentum
    mid = (h + l) / 2
    mid_diff = mid - SHIFT(mid, 5)

    # Normalize range and volume to mitigate outlier impact on the cross-section
    # Using EMA(v, 10) to provide a stable liquidity proxy for the denominator
    range_norm = RANK(h - l)
    vol_norm = RANK(EMA(v, 10))
    
    # Combine momentum with liquidity-adjusted range
    # The denominator uses a small epsilon to prevent division by zero
    raw = mid_diff * (range_norm / (vol_norm + 1e-9))

    # Beta-neutralization using a 30-bar window for better hourly adaptation
    # This ensures the factor is truly idiosyncratic, filtering systemic beta risk
    beta = REGBETA(raw, mkt, 30)
    resid = raw - beta * mkt

    # Smooth the factor with an EMA(30) window to balance persistence and responsiveness
    # This window is tuned to reduce churn without over-damping the signal
    factor = EMA(resid, 30)

    # Final cross-sectional normalization to stabilize distribution for the B2 book
    return ZSCORE(factor)