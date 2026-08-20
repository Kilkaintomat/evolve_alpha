from __future__ import annotations
import pandas as pd
from helper import TS_SUM, SHIFT, ZSCORE, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting necessary raw data for cross-sectional calculations
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Price Momentum Component: Gap-based logic (GTJA #187 evolution)
    # Measures if the current day has a stronger upside bias than the previous day
    gap_signal = (h - o).where(o > SHIFT(o, 1), 0.0)
    momentum = TS_SUM(gap_signal, 10)
    
    # 2. Microstructure Component: VWAP-to-Close ratio
    # Captures intraday reversal pressure; if close > vwap, it may suggest short-term exhaustion
    liquidity_signal = (c / vwap) - 1.0
    
    # 3. Combine and smooth to control turnover
    # Combining momentum and liquidity anomalies into a single signal
    raw_signal = momentum + liquidity_signal
    smoothed_signal = DECAYLINEAR(raw_signal, 10)
    
    # 4. Cross-sectional normalization for rank-based stability
    # ZSCORE improves the robustness of the ranking against extreme values
    return ZSCORE(smoothed_signal)