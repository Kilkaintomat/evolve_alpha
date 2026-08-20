from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_CORR, DELTA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for daily calculations
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = panel['close'].unstack('secid').shift(1)
    c = panel['close'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Multi-scale Corwin-Schultz spread proxy (5d and 20d blend)
    # Reduces sensitivity to high-frequency noise while maintaining microstructure information
    ratio = (np.log(h / l))**2
    def get_spread(window):
        beta = ratio.rolling(2).max().rolling(window).mean()
        gamma = (np.log(h.rolling(2).max() / l.rolling(2).min()))**2
        return (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))

    spread = 0.5 * get_spread(5) + 0.5 * get_spread(20)

    # 2. Extended-horizon overnight liquidity gap
    # Using a 20-day average of the gap to smooth out noise and increase information horizon
    gap = (o - prev_c) / (prev_c + 1e-9)
    gap_smoothed = TS_MEAN(gap, 20)
    
    # 3. Macro regime filter (USDRUB 20-day trend)
    # Captures systemic FX risk which is highly relevant for MOEX liquid assets
    macro_filter = np.sign(DELTA(usdrub, 20))

    # 4. Alpha synthesis: Combining microstructure (spread) and mean-reverting sentiment (gap)
    # Flipped sign to align with observed residual return correlation
    raw_signal = - (gap_smoothed * spread) * macro_filter

    # 5. Adaptive Smoothing: Increased window to 45 to reduce turnover and align with T+1 execution costs
    smoothed = EMA(raw_signal, 45)

    # 6. Final cross-sectional RANK to enforce uniform distribution
    return RANK(smoothed)