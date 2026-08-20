from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, SHIFT, TS_CORR, SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Momentum: 60-day price change, liquidity-weighted to prioritize stable names
    mom = (adj_c - SHIFT(adj_c, 60)) / (RANK(val) + 1e-6)

    # 2. Overnight Gap with Regime Conditioning (Persistence)
    # Check if the gap aligns with the market regime to filter structural alpha
    gap = (o / SHIFT(c, 1)) - 1.0
    gap_persistence = TS_CORR(gap, mkt, 20)
    gap_signal = gap * gap_persistence

    # 3. Microstructure: Normalized Parkinson volatility
    # Captured as ZSCORE to keep the signal within a standard range
    parkinson_vol = ZSCORE(np.log(h / l)**2)

    # 4. Macro-Interaction: Tilt signals based on the 22-day USDRUB trend
    # This captures potential FX sensitivity in the broader Russian market
    macro_trend = SLOPE_T(usdrub, 22)

    # 5. Composite signal: Combine via RANK to ensure robust cross-sectional ordering
    # Each component is ranked independently to prevent outlier dominance
    raw_signal = RANK(mom) + RANK(gap_signal) - RANK(parkinson_vol)
    
    # Apply macro-tilt to the composite to favor regimes where this mechanism persists
    tilted_signal = raw_signal * RANK(macro_trend)

    # 6. Smoothing: Use 4-bar EMA to improve signal responsiveness
    # Reducing the window helps capture alpha faster while limiting excessive churn
    return EMA(tilted_signal, 4)