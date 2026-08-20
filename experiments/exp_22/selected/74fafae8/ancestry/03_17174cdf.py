from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, SIGNEDPOWER, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    # Using vwap for microstructure sensitivity as per lineage intelligence
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Trend component: Position relative to 30-day range
    # Captured as a normalized range to provide a stable cross-sectional anchor
    rng = (h.rolling(30).max() - l.rolling(30).min()).replace(0.0, np.nan)
    trend_pos = (c - l.rolling(30).min()) / rng
    
    # 2. Microstructure: Close to VWAP deviation
    # Identifies short-term mean-reverting pressure
    pressure = (c / vwap.replace(0.0, np.nan)) - 1.0

    # 3. Liquidity-Aware Overnight Gap: Scale by relative volume conviction
    # Gap component captures overnight inefficiencies, scaled by volume to filter noise
    rel_vol = v / v.rolling(60).median().replace(0.0, np.nan)
    gap = ((o / prev_c) - 1.0) * rel_vol
    
    # 4. Adaptive Parkinson Volatility: Use a dual-window ratio to detect regime shifts
    # Ratio of short-term (10) to long-term (60) volatility scales exposure dynamically
    parkinson = (np.log(h / l + 1e-9) ** 2) / (4.0 * np.log(2.0))
    vol_short = EMA(parkinson, 10)
    vol_long = EMA(parkinson, 60)
    vol_norm = (vol_short / (vol_long + 1e-9)).pow(0.5)
    
    # 5. Composite signal: Combine components with rank-based robustness
    # Signal emphasizes gap (overnight) and trend, tempered by microstructure pressure
    raw_signal = (RANK(trend_pos) + RANK(gap) - RANK(pressure)) / (vol_norm + 1e-9)
    
    # 6. Smooth signal with EMA(10) to improve recency compared to the previous EMA(20)
    # ZSCORE ensures robust cross-sectional distribution, while EMA reduces noise
    return ZSCORE(EMA(SIGNEDPOWER(raw_signal, 1.2), 10))