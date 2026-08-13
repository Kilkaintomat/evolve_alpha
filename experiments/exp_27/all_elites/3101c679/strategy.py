from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Gap vs Intraday Return
    # Capture reversal tendencies by comparing the overnight gap to the intraday trend.
    gap = (open_p / close.shift(1)) - 1
    intraday = (close / open_p) - 1
    gap_signal = -np.sign(gap) * np.abs(intraday)

    # 2. Liquidity Shock: Amihud-inspired relative flow
    # Use Amihud ratio to weight observations by institutional impact.
    # Using a 20-bar mean to capture current liquidity regime.
    amihud = np.abs(ret) / (val + 1e-9)
    liquidity_shock = amihud / (TS_MEAN(amihud, 20) + 1e-9)

    # 3. Composite Signal Construction
    # Interaction of gap-driven reversal with liquidity shocks filters for high-conviction events.
    raw_signal = gap_signal * liquidity_shock

    # 4. Turnover Optimization
    # Reduced decay window to 45 bars to improve signal responsiveness
    # while remaining within the bounds of the turnover penalty requirements.
    smoothed = DECAYLINEAR(raw_signal, 45)

    # Final cross-sectional ranking provides a stable input for the B2 book.
    # Using pure RANK for robustness against outliers in projection.
    return RANK(smoothed)