from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, DECAYLINEAR, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing.
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-9)

    # 1. Microstructure: Volume-scaled Price-VWAP deviation for liquidity pressure.
    liquidity_dev = ((c - vwap) / (vwap + 1e-9)) * turnover

    # 2. Overnight Sentiment: Captures gap risk/opportunity orthogonal to intraday.
    gap = (o / prev_c) - 1.0
    rel_vol = val / TS_MEAN(val, 60)
    overnight_sentiment = RANK(gap) * RANK(rel_vol)

    # 3. Path Quality: 20-day trend quality component to capture directionality.
    vol = TS_STD(ret, 20).replace(0, 1e-9)
    trend_quality = ret.rolling(20).mean() / vol

    # 4. Composite signal combining microstructure and trend components.
    # Weights are standardized; we add volatility scaling to normalize intensity across regimes.
    raw_signal = ZSCORE(-0.5 * liquidity_dev) + ZSCORE(overnight_sentiment) + ZSCORE(trend_quality)
    vol_scale = TS_STD(ret, 60).replace(0, 1e-9)
    scaled_signal = raw_signal / vol_scale

    # 5. Smoothing: Apply DECAYLINEAR to improve signal stability and reduce turnover costs.
    # Reduced window to 10 to improve responsiveness and reduce IC decay.
    smoothed_signal = DECAYLINEAR(scaled_signal, 10)

    # 6. Final Ranking: Cross-sectional normalization for the long-only book.
    return RANK(smoothed_signal)