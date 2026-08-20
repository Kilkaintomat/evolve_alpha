from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Microstructure: Corwin-Schultz spread proxy
    # Measures intraday price range as a proxy for liquidity-driven friction; high ranges indicate higher costs
    hl_ratio = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    spread_friction = RANK(EMA(hl_ratio, 10))

    # 2. Volume-conditioned overnight momentum conviction
    # Captures sentiment divergence at open, weighted by relative volume to filter noise
    gap = (o / prev_c) - 1.0
    rel_vol = v / TS_MEAN(v, 60).replace(0.0, np.nan)
    sentiment = RANK(gap) * RANK(rel_vol)

    # 3. Regime-aware volatility suppression
    # Parkinson vol captures intraday range; dampens speculative lottery-stock noise
    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (1.0 + RANK(EMA(parkinson, 21)))

    # 4. Intraday price action reversal
    # Captures mean-reversion pressure; ZSCORE makes it robust to magnitude scale
    reversal = -ZSCORE((c / o) - 1.0)

    # 5. Multiplicative Signal Construction
    # Combining structural anomalies to ensure directional confirmation
    # We use a multiplicative structure to force alignment between sentiment and reversal
    raw_signal = (sentiment + reversal) * vol_dampener - spread_friction

    # 6. Signal Smoothing: Responsive decay window
    # Reduced to 20 bars to improve responsiveness and reduce turnover compared to 60-bar parent
    return RANK(DECAYLINEAR(raw_signal, 20))