from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, np.nan)
    adj_c = panel['adj_close'].unstack('secid')
    
    # 1. Microstructure: Amihud Illiquidity proxy to capture friction-based risk premium
    # Using ret / value captures price impact per unit of ruble turnover
    ret = adj_c.pct_change()
    amihud = abs(ret) / (val + 1e-9)
    amihud_signal = -RANK(amihud)

    # 2. Trend: Short-term microstructure momentum
    # Using 5-day window to remain responsive to recent regimes
    mom = RANK(adj_c / adj_c.shift(5) - 1.0)

    # 3. Microstructure: Corwin-Schultz spread proxy (Intraday range)
    # Normalizing by log(2) to capture daily bid-ask pressure
    cs_spread = -RANK((np.log(h / l)**2) / (4.0 * np.log(2.0)))

    # 4. Sentiment: Overnight gap interaction
    # Multiplicative interaction ensures gap signal is conditioned by intraday volume
    rel_vol = v / TS_MEAN(v, 60)
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(gap) * RANK(rel_vol)

    # 5. Composite Construction
    # Using multiplicative and additive structure to force high-conviction signals
    # Amhihud and CS spread provide the liquidity floor
    raw_signal = (amihud_signal + cs_spread) * (mom + gap_signal)

    # 6. Signal Persistence
    # Using 5-bar decay to be responsive to information decay while capturing transient alpha
    return RANK(DECAYLINEAR(raw_signal, 5))