from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_CORR, TS_MEAN, TS_MAX, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close = panel['close'].unstack('secid')
    close_prev = close.shift(1)
    value = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (60d window)
    # Provides a measure of structural liquidity costs
    ratio = (np.log(high / low))**2
    beta = ratio.rolling(2).max().rolling(60).mean()
    gamma = (np.log(high.rolling(2).max() / low.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))

    # 2. Amihud Illiquidity: Price impact per unit of volume
    # Capture susceptibility to liquidity shocks, additive to spread
    amihud = (ret.abs() / value).rolling(60).mean()

    # 3. Sentiment Decomposition: 5d smoothed Gap/Intraday divergence
    # Captures non-trading hour sentiment vs daily flow; 5d smoothing adds persistence
    gap = (open_p / close_prev) - 1.0
    intraday = (close / open_p) - 1.0
    sentiment = ZSCORE(gap.rolling(5).mean()) - ZSCORE(intraday.rolling(5).mean())

    # 4. Path Quality: Distance from 63d high (additive rank adjustment)
    # Prevents holding assets in deep structural downtrends
    high63 = TS_MAX(high, 63)
    path_quality = RANK(close / (high63 + 1e-9))

    # 5. Signal Synthesis: Additive rank blending to prevent outlier dominance
    # Combine microstructure friction, sentiment, and path quality
    raw_signal = RANK(spread) + RANK(amihud) + RANK(sentiment) + path_quality

    # 6. Smoothing: 20d EMA reduces turnover churn
    # Ensures the signal reflects structural trends rather than transient microstructure noise
    smoothed = EMA(raw_signal, 20)

    # Final cross-sectional rank for stable beta-neutral book positioning
    return RANK(smoothed)