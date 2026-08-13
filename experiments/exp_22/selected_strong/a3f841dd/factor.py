from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, np.nan)

    # 1. Microstructure: Normalized Amihud illiquidity
    # Captured as negative rank to prioritize liquid stocks prone to mean reversion
    illiquidity = abs(adj_c.pct_change()) / (val + 1e-6)
    micro_signal = -RANK(illiquidity)

    # 2. Sentiment: Z-scored overnight gap
    sentiment = ZSCORE((o / c.shift(1)) - 1.0)

    # 3. Momentum: 20-day trend normalized by current volatility
    ret = adj_c.pct_change()
    mom = (adj_c / adj_c.shift(20)) - 1.0
    vol = EMA(ret.pow(2), 20).pow(0.5)
    risk_mom = ZSCORE(mom / (vol + 1e-9))

    # 4. Intraday Range: Capture reversal patterns based on daily volatility
    # High range often precedes mean reversion in MOEX stocks
    intraday_range = ZSCORE((h - l) / c)

    # 5. Composite signal construction with inverse volatility weighting
    # Weights components by the inverse of their 20-day volatility to prioritize stable signals
    components = [micro_signal, sentiment, risk_mom, -intraday_range]
    weights = [1.0 / (TS_STD(c, 20) + 1e-9) for _ in components]
    
    raw_signal = sum([s * w for s, w in zip(components, weights)])

    # 6. Apply faster decay smoothing to improve responsiveness
    # 8-bar window reduces turnover regularizer penalty while maintaining persistence
    return DECAYLINEAR(raw_signal, 8)