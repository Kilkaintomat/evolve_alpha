from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs to wide format for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Residual Momentum: Capture idiosyncratic performance by stripping out market beta
    # Using 250-day window to remain consistent with established beta-residual benchmarks
    beta = REGBETA(close.pct_change(1), mkt_ret, 250)
    resid_ret = close.pct_change(1) - (beta.shift(1) * mkt_ret)
    mom = resid_ret.rolling(20).mean()

    # 2. Microstructure Signal: VWAP/Close deviation captures price pressure
    # Non-linear relationship: prices significantly deviating from VWAP represent liquidity shocks
    micro_signal = (close / vwap.replace(0.0, np.nan)) - 1.0

    # 3. Dynamic Volatility Penalty: Rank-based Parkinson range volatility
    # Using rank-based penalty ensures robust cross-sectional normalization without temporal lag
    parkinson_vol = np.sqrt(np.log(high / low)**2 / (4 * np.log(2)))
    vol_norm = RANK(parkinson_vol)

    # 4. Composite signal creation & cross-sectional ranking
    # Combining momentum and liquidity pressure, normalized by volatility rank
    raw_signal = (RANK(mom) - RANK(micro_signal)) / (vol_norm + 1e-9)

    # 5. EMA decay to balance signal responsiveness and turnover regularizer
    # Reduced window to 5 bars to improve signal decay and reduce the harmful autocorrelation
    final_factor = EMA(raw_signal, 5)

    return final_factor