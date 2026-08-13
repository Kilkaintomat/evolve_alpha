from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_CORR, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price/volume primitives
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy for liquidity friction
    # Measures transient liquidity shocks using high/low price ratios; window shortened to 5
    ratio = (np.log(h / l))**2
    beta = ratio.rolling(2).max().rolling(5).mean()
    gamma = (np.log(h.rolling(2).max() / l.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))

    # 2. Overnight Gap: Captures information/liquidity friction from non-trading hours
    gap = (o / c.shift(1)) - 1.0

    # 3. Relationship Strength: Short-window correlation (5d) for transient anomalies
    # Captures volume-price conviction in the liquidity regime; window reduced to 5
    mid = (h + l) / 2
    adv5 = TS_MEAN(val, 5)
    conviction = TS_CORR(mid, adv5, 5)

    # 4. Path Quality: Penalty for stocks far below their 20d high to avoid liquidity traps
    # This prevents the factor from ranking 'downtrending junk' highly after a liquidity spike
    high20 = TS_MAX(h, 20)
    path_quality = c / (high20 + 1e-9)

    # 5. Alpha Synthesis: Combine friction with overnight gaps and conviction
    # Friction (spread) acts as the anomaly magnitude, gap/conviction as filters
    # Path quality serves as a gate to exclude stocks in poor structural health
    raw_signal = ((conviction * spread) + gap) * path_quality

    # 6. Smoothing: Faster 5d EMA reduces lag to align with 1.5d decay horizon
    # Balanced to preserve signal without excessive turnover costs
    smoothed = EMA(raw_signal, 5)

    # Final cross-sectional rank for stable beta-neutral book positioning
    return RANK(smoothed)