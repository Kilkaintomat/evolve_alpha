from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price/volume primitives
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy for liquidity friction
    # Measures transient liquidity shocks using high/low price ratios
    ratio = (np.log(h / l))**2
    beta = ratio.rolling(2).max().rolling(20).mean()
    gamma = (np.log(h.rolling(2).max() / l.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))

    # 2. Overnight Gap: Captures information/liquidity friction from non-trading hours
    # Adding this complements intraday spread data
    gap = (o / c.shift(1)) - 1.0

    # 3. Relationship Strength: Short-window correlation (15d) for transient anomalies
    # Captures volume-price conviction in the liquidity regime
    mid = (h + l) / 2
    adv20 = TS_MEAN(val, 20)
    conviction = TS_CORR(mid, adv20, 15)

    # 4. Alpha Synthesis: Combine friction with overnight gaps and conviction
    # Friction (spread) acts as the anomaly magnitude, gap/conviction as filters
    raw_signal = (conviction * spread) + gap

    # 5. Smoothing: Faster 15d EMA reduces lag and improves RankIC
    # Balanced to preserve signal without excessive turnover
    smoothed = EMA(raw_signal, 15)

    # Final cross-sectional rank for stable beta-neutral book positioning
    return RANK(smoothed)