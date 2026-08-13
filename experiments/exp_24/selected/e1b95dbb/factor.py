from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs to wide format (begin x secid)
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')

    # 1. Residual Performance (30-day Beta for dynamic tracking)
    beta = REGBETA(ret, mkt, 30)
    res_ret = ZSCORE(ret - beta.shift(1) * mkt)

    # 2. Spread Innovation (Microstructure shock detection)
    # Measuring Delta of spread captures sudden liquidity liquidity friction shocks
    hl_spread = np.log(h / (l + 1e-9))**2
    spread_innov = DELTA(hl_spread.rolling(20).mean(), 1)

    # 3. Dividend Seasonality Anchor
    # Excess yield relative to historical mean provides a macro-fundamental anchor
    mean_div = div_yield.rolling(252).mean()
    div_conviction = ZSCORE(div_yield - mean_div)

    # 4. Volatility-of-Volatility penalty
    # Suppress names with unstable price paths to improve Martin_recency consistency
    vol_20 = (np.log(h / (l + 1e-9))**2).rolling(20).std()
    vol_penalty = ZSCORE(vol_20)

    # 5. Signal Synthesis
    # Combine residuals with friction innovation and yield-seasonality
    # Using 15-day decay window for improved responsiveness to regime shifts
    raw_signal = res_ret - 0.5 * RANK(spread_innov) + 0.2 * RANK(div_conviction) - 0.3 * RANK(vol_penalty)
    smoothed = EMA(raw_signal, 15)

    # Final ranking for cross-sectional consistency
    return RANK(smoothed)