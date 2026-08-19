from __future__ import annotations
import pandas as pd
from helper import TS_SUM, SHIFT, ZSCORE, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume data for intraday and overnight analysis
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    # Calculate liquidity proxy: relative turnover ratio (v / median v over 20 bars)
    # This helps identify liquid vs illiquid momentum regimes
    adv20 = TS_MEAN(v, 20)
    liquidity_tilt = v / (adv20 + 1e-9)
    # Overnight gap: measure the difference between current open and previous close
    overnight_gap = (o - SHIFT(c, 1)) / (SHIFT(c, 1) + 1e-9)
    # Intraday momentum component: high-low range relative to open-close distance
    # Smooth over 10 bars to reduce sensitivity to single-day noise
    momentum_base = (h - l) / (c + 1e-9)
    # Combine the mechanisms: momentum filtered by liquidity and overnight information
    # Use ZSCORE to create a continuous cross-sectional factor
    signal = TS_SUM(momentum_base * liquidity_tilt + overnight_gap, 10)
    return ZSCORE(signal)