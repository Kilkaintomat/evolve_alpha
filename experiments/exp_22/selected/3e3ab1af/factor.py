from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive series to cross-sectional frames
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid').replace(0, np.nan)
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, np.nan)

    # 1. Beta-Residualized Momentum: Isolate idiosyncratic price trends
    # Using 20-day window to capture short-term microstructure-driven trends while removing beta index exposure
    ret = adj_c.pct_change()
    beta = REGBETA(ret, mkt_ret, 20)
    beta_residual = ret - beta.shift(1) * mkt_ret
    mom = beta_residual.rolling(20).sum()

    # 2. Dynamic Amihud Illiquidity: Adaptive liquidity shock detection
    # Dividing by 60-day rolling median value provides a normalized shock signal
    illiquidity = abs(ret) / (val + 1e-6)
    med_illiquidity = illiquidity.rolling(60).median()
    micro_signal = -RANK(illiquidity / (med_illiquidity + 1e-9))

    # 3. Sentiment: Z-scored overnight gap
    # Captures mean-reversion potential in overnight volatility
    gap = (o / c.shift(1)) - 1.0
    sentiment = ZSCORE(gap)

    # 4. Composite signal construction
    # Additive signal construction maintains sensitivity to all three components
    raw_signal = micro_signal + sentiment + RANK(mom)

    # 5. Decay smoothing for turnover management
    # Using 10-day DECAYLINEAR to balance turnover penalty with signal decay horizon
    return DECAYLINEAR(raw_signal, 10)