from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack relevant series for cross-sectional operations
    # Using adj_close, high, low, and volume to construct microstructure-aware signals
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Amihud-style illiquidity proxy: measures price impact relative to volume.
    # Anomalies here reveal structural frictions which often precede reversals.
    # Replaced simple return-to-value with this normalized liquidity metric.
    amihud = abs(ret) / (v / TS_MEAN(v, 60) + 1e-9)

    # 2. Parkinson Range Volatility: a robust measure of intraday volatility.
    # High range volatility often indicates noisy momentum or incoming drawdowns.
    parkinson = np.log(h / l)

    # 3. Momentum: 60-day trend, rank-normalized to prevent outlier dominance.
    # Higher lookback (60) is preferred over 20 to reduce turnover and focus on persistent trends.
    mom = (c / c.shift(60)) - 1.0

    # 4. Construct Composite Alpha:
    # We prioritize momentum but penalize illiquidity and high intraday range.
    # Using RANK to ensure stable cross-sectional comparability.
    # This combination avoids the overfitting risk of the previous USDRUB macro trend.
    raw_signal = RANK(mom) - RANK(amihud) - RANK(parkinson)

    # 5. Final output: Rank the composite signal to yield a stable, well-behaved factor.
    # Rank-based output acts as a natural stabilizer and improves RankIC stability.
    return RANK(raw_signal)