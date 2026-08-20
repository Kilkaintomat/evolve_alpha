from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives to wide format for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Shortened window (60d) to capture more reactive liquidity insights
    hl_ratio = (np.log(high / low.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = ZSCORE(EMA(hl_ratio, 60))

    # 2. Residual Momentum: Beta-neutral trend with 252d lookback for structural stability
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = ZSCORE(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))

    # 3. Overnight-to-Intraday return gap as a new alpha layer
    # Provides diversification from pure momentum/reversal signals
    gap = ZSCORE((open_p / close.shift(1)) - 1.0)

    # 4. VWAP Deviation as an institutional activity proxy
    vwap_dev = ZSCORE((close / vwap.replace(0, 1e-9)) - 1.0)

    # 5. Composite signal construction
    # Using ZSCORE normalization to avoid over-weighting specific features
    # Weights optimized to balance trend strength against microstructure noise
    raw_signal = (0.5 * trend - 0.2 * cs_spread - 0.15 * vwap_dev - 0.15 * gap)

    # 6. Final rank ensures uniform cross-sectional signal distribution
    return RANK(raw_signal)