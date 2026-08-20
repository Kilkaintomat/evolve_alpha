from __future__ import annotations
import pandas as pd
from helper import SCALE, TS_MEAN, TS_SUM, ZSCORE, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting core price/volume components for feature construction
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. VWAP-Close divergence: captures mean-reversion signals relative to intraday value
    # Smoothed over 20 days to improve persistence over 1-day noise
    vwap_divergence = TS_MEAN(vw / c - 1.0, 20)

    # 2. Amihud-based liquidity filter: divide absolute return by value to sense price impact
    # Low turnover / high impact names should carry a premium in beta-neutral strategies
    amihud = TS_MEAN(ret.abs() / (val + 1e-6), 20)

    # Normalize components using ZSCORE to ensure stable cross-sectional weights
    # This mitigates the rigid turnover issue where one component dominates the cross-section
    factor = -ZSCORE(vwap_divergence) + ZSCORE(amihud)

    # Final scaling to maintain a consistent cross-sectional footprint
    return SCALE(factor)