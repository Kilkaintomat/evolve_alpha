from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_CORR, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = panel['close'].unstack('secid').shift(1)
    v = panel['volume'].unstack('secid')
    c = panel['close'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Multi-scale Corwin-Schultz spread proxy (blending 5d and 20d)
    # Reduces sensitivity to high-frequency noise by averaging two decay windows
    ratio = (np.log(h / l))**2
    def get_spread(window):
        beta = ratio.rolling(2).max().rolling(window).mean()
        gamma = (np.log(h.rolling(2).max() / l.rolling(2).min()))**2
        return (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))

    spread = 0.5 * get_spread(5) + 0.5 * get_spread(20)

    # 2. Overnight liquidity gap
    gap = (o - prev_c) / (prev_c + 1e-9)
    
    # 3. Macro regime filter (USDRUB trend sign)
    # Helps adapt the signal to systemic FX regime shifts common in MOEX
    macro_filter = np.sign(DELTA(usdrub, 20))

    # 4. Alpha synthesis: Flipped sign for raw_signal as per IC analysis
    # Signal is conditioned by macro sentiment to ensure stability
    raw_signal = - (gap * spread) * macro_filter

    # 5. Smoothing: Balanced EMA window to reduce turnover without excessive lag
    # Faster than 20d to improve responsiveness to microstructure shifts
    smoothed = EMA(raw_signal, 10)

    # 6. Cross-sectional RANK to enforce uniform distribution
    return RANK(smoothed)