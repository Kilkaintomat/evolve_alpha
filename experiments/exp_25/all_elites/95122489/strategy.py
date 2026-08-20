from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, TS_MEAN, SHIFT
from seed_pools.ops import SMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives required for cross-sectional operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    # Parkinson range volatility: log(high/low)^2 proxies intraday price dispersion
    # 20-day window chosen to balance responsiveness and signal noise reduction
    parkinson_vol = SMA_CN(np.log(high / low) ** 2, 20, 1)
    # Overnight gap return: log(open/prev_close) captures overnight information flow
    # This provides a distinct alpha source relative to intraday range volatility
    gap_ret = np.log(open_p / SHIFT(close, 1))
    # Liquidity-adjusted volatility: normalize range volatility by recent turnover
    # Higher values relative to liquidity are often associated with microstructure inefficiency
    liquidity_adj_vol = parkinson_vol / (SMA_CN(turnover, 20, 1) + 1e-9)
    # Combine volatility-liquidity factor with gap reversion (contrarian component)
    # Ranking the interaction helps standardize the signal for the long-only book
    combined_signal = RANK(liquidity_adj_vol) - 0.5 * RANK(gap_ret)
    return RANK(combined_signal)