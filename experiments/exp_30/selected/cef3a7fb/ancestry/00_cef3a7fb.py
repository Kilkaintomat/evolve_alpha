from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    # Calculate liquidity pressure: deviation of VWAP from close relative to volume scale
    # Institutional footprint often leaves VWAP-to-Close price drifts that revert.
    liquidity_pressure = (vwap - close) / (close + 1e-9)
    # Normalizing with ZSCORE to ensure cross-sectional consistency and remove scaling bias
    # This prevents extreme outliers from dominating the cross-section.
    z_score_pressure = ZSCORE(liquidity_pressure)
    # Applying DECAYLINEAR to smooth signal persistence over a 20-bar horizon
    # This directly addresses the high turnover penalty observed in the lineage.
    smoothed_factor = DECAYLINEAR(z_score_pressure, 20)
    # Returning the final ranked cross-sectional factor for the long-only book
    return RANK(smoothed_factor)