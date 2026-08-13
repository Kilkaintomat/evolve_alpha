from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_CORR, TS_MEAN, TS_MAX, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core primitives
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    cp = c.shift(1)
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy, window extended to 60 for stability
    # Measures liquidity cost frictions; robust against short-term noise
    ratio = (np.log(h / l))**2
    beta = ratio.rolling(2).max().rolling(60).mean()
    gamma = (np.log(h.rolling(2).max() / l.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))

    # 2. Decomposition: Overnight gap vs Intraday return
    # Captures sentiment during non-trading hours vs daily liquidity flows
    gap = (o / cp) - 1.0
    intraday = (c / o) - 1.0
    sentiment_divergence = ZSCORE(gap) - ZSCORE(intraday)

    # 3. Relationship Strength: 60d conviction (volume-price correlation)
    # Captures medium-term institutional conviction rather than transient shocks
    mid = (h + l) / 2
    adv60 = TS_MEAN(val, 60)
    conviction = TS_CORR(mid, adv60, 60)

    # 4. Path Quality: Penalty for stocks far below their 63d high
    # Prevents holding 'value traps' during liquidity-driven surges
    high63 = TS_MAX(h, 63)
    path_quality = c / (high63 + 1e-9)

    # 5. Alpha Synthesis: Additive rank blending
    # Combine friction (spread) with sentiment divergence and conviction
    # Additive ranking avoids extreme outliers caused by multiplication
    raw_signal = RANK(spread) + RANK(sentiment_divergence) + RANK(conviction)
    
    # Apply path quality gate to focus signal on structurally healthy names
    final_signal = raw_signal * path_quality

    # 6. Smoothing: 20d EMA reduces turnover while maintaining reaction to structural shifts
    smoothed = EMA(final_signal, 20)

    # Final cross-sectional rank for stable beta-neutral book positioning
    return RANK(smoothed)