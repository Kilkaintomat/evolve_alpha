from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = panel['close'].unstack('secid').shift(1)
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    c = panel['close'].unstack('secid')

    # 1. Microstructure friction: Corwin-Schultz spread proxy (15d horizon)
    # Measures transient liquidity shocks; shorter window catches more signal
    ratio = (np.log(h / l))**2
    beta = ratio.rolling(2).max().rolling(15).mean()
    gamma = (np.log(h.rolling(2).max() / l.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))

    # 2. Overnight liquidity gap: (Open - PrevClose) / Close
    # Captures overnight information diffusion/liquidity gaps
    gap = (o - prev_c) / (c + 1e-9)
    
    # 3. Conviction: Price-volume relationship (15d window)
    # Correlation of volatility/returns with volume indicates high-conviction events
    mid = (h + l) / 2
    vol_conviction = TS_CORR(mid, v, 15)

    # 4. Alpha synthesis: Spread friction damped by gap and conviction
    # Use gap * conviction as a directional bias against the spread friction
    raw_signal = (gap * vol_conviction) * spread

    # 5. Smoothing: Faster EMA (20d) to increase signal agility
    # Reduces lag while maintaining enough stability to lower turnover
    smoothed = EMA(raw_signal, 20)

    # 6. Cross-sectional RANK to enforce uniform distribution
    # Improves book stability relative to ZSCORE in the presence of regime outliers
    return RANK(smoothed)