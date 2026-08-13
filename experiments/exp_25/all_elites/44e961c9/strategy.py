from __future__ import annotations
import pandas as pd
from helper import REGBETA, EMA, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Volatility-scaled microstructure signal
    # Use High-Low range to normalize the price pressure
    range_val = (h - l) + 1e-9
    raw_signal = (h - o) / range_val

    # 2. Market-residualization to isolate idiosyncratic alpha
    # Filters out beta-related returns to focus on stock-specific opportunities
    beta = REGBETA(ret, mkt, 250).shift(1)
    residual_signal = raw_signal - (beta * mkt)

    # 3. Temporal smoothing via EMA
    # Reduces signal noise and turnover by slowing down factor adaptation
    smoothed_signal = EMA(residual_signal, 20)

    # 4. Cross-sectional ranking ensures stable book membership
    # ZSCORE standardizes input range before final rank
    return RANK(ZSCORE(smoothed_signal))