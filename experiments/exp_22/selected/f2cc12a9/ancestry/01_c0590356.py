from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Increased window to 60d to reduce noise and lower signal turnover
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 60))

    # 2. Dynamic Volatility: Parkinson range stability
    # Normalized by 126d baseline to capture regime-based volatility cycles
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 60) / (EMA(park, 126) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum using 126-day window
    # Reduced weight to allow for gap/microstructure signals
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))

    # 4. Overnight Gap: Sentiment signal independent of intraday trends
    # Provides orthogonal signal source to reduce style overlap
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(EMA(gap, 20))

    # 5. Vol-Volume Interaction: Style diversification
    # Scale volatility by relative volume to identify liquidity-backed price trends
    vol_int = RANK(TS_STD(ret, 20) * (vol / TS_MEAN(vol, 60)))

    # 6. Composite Signal construction
    # Rebalanced weights to prioritize stability (lower trend weight, higher microstructure weight)
    # Log-scaling vol_term to prevent extreme outliers
    raw_signal = (0.25 * trend + 0.3 * vol_int - 0.2 * cs_spread + 0.25 * gap_signal) / (np.log(1.0 + vol_term) + 1e-9)

    # 7. Final ranking provides cross-sectional factor
    # Cross-sectional rank ensures uniform signal distribution
    return RANK(raw_signal)