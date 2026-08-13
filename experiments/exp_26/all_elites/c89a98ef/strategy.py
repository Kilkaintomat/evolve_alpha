from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector operations
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = panel['close'].unstack('secid').shift(1)
    v = panel['volume'].unstack('secid')
    c = panel['close'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure friction: Corwin-Schultz spread proxy (15d horizon for noise reduction)
    ratio = (np.log(h / (l + 1e-9)))**2
    beta = ratio.rolling(2).max().rolling(15).mean()
    gamma = (np.log(h.rolling(2).max() / l.rolling(2).min() + 1e-9))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))

    # 2. Overnight liquidity gap: (Open - PrevClose) / Close
    # Captures significant overnight information diffusion
    gap = (o - prev_c) / (c + 1e-9)
    
    # 3. Conviction: Price-volume relationship (15d window) captures high-conviction events
    mid = (h + l) / 2
    vol_conviction = TS_CORR(mid, v, 15)

    # 4. Macro-conditioning: Filter signal by the sign of the 20-day USDRUB trend
    # This helps in filtering regimes where currency volatility dominates local equity
    usdrub_trend = np.sign(usdrub - usdrub.shift(20))

    # 5. Alpha synthesis with sign flip to address negative RankIC
    # The logic is inverted to exploit mean reversion properties of liquidity friction
    raw_signal = -(gap * vol_conviction) * spread * usdrub_trend

    # 6. Smoothing: Faster EMA (8d) to better capture rapid liquidity-driven reversals
    # Reducing window increases responsiveness to 1-bar signal decay
    smoothed = EMA(raw_signal, 8)

    # 7. Final RANK to standardize across cross-sections
    # RANK is invariant to magnitude outliers and improves stability for the B2 book
    return RANK(smoothed)