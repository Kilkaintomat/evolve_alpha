from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, RANK, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking cross-sectional data efficiently
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Overnight Sentiment: Captures gap risk/opportunity orthogonal to intraday
    gap = (o / prev_c) - 1.0
    # Scale by relative volume to ensure sentiment reflects institutional participation
    rel_vol = val / TS_MEAN(val, 60).replace(0.0, np.nan)
    overnight_sentiment = RANK(gap) * RANK(rel_vol)

    # 2. Short-term Reversal: 5-day return inverse
    # Captures immediate mean reversion to dampen momentum-crowding
    rev_signal = -ret.rolling(5).sum()

    # 3. Path Quality: Volatility-adjusted return consistency
    # Replaces static trend anchors to capture consistent directional pressure
    vol = TS_STD(ret, 20).replace(0.0, np.nan)
    quality_signal = ret.rolling(20).mean() / vol

    # 4. Composite Construction: Combining microstructure and trend quality
    # Normalizing into cross-sectional Z-scores to ensure equal contribution
    raw_signal = ZSCORE(overnight_sentiment) + ZSCORE(rev_signal) + ZSCORE(quality_signal)

    # 5. Smoothing and ranking
    # Shortened decay window (12) captures alpha before information decay hits 40 bars
    # This balances the turnover penalty while maintaining signal responsiveness
    return RANK(DECAYLINEAR(raw_signal, 12))