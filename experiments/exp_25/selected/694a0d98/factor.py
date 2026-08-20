from __future__ import annotations
import numpy as np
import pandas as pd
from helper import ZSCORE, RANK, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Momentum: 60-bar log return
    momentum = np.log(c / c.shift(60))
    # 2. Divergence: Price to VWAP
    divergence = (c - vwap) / vwap
    # 3. Overnight Gap: Open relative to previous close
    gap = (o - prev_c) / prev_c

    # Smooth all components with DECAYLINEAR to reduce turnover
    # 60-bar decay balances responsiveness and signal stability
    m_smooth = DECAYLINEAR(momentum, 60)
    d_smooth = DECAYLINEAR(divergence, 60)
    g_smooth = DECAYLINEAR(gap, 60)

    # Calculate inverse volatility for weighting to stabilize RankIC
    # Use small epsilon to avoid division by zero
    vol_w = 1.0 / (TS_STD(momentum, 60) + 1e-9)

    # Combine signals: momentum, negative divergence (mean reversion), and gap
    # Use volatility-scaled components to optimize the risk-return profile
    signal = (m_smooth * vol_w) - (d_smooth * vol_w) + (g_smooth * vol_w)

    # Rank and ZSCORE to ensure market-neutral ranking and cross-sectional stability
    return ZSCORE(RANK(signal))