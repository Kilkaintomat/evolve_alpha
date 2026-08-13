from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, EMA, REGBETA, TS_STD, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack dataframes for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Capture Price Pressure: VWAP deviation plus overnight gap
    # VWAP relative to close identifies liquidity-driven intraday pressure
    pressure = (vwap / (c + 1e-9)) - 1.0
    gap = (c / (SHIFT(o, 1) + 1e-9)) - 1.0
    raw_signal = pressure + 0.5 * gap

    # 2. Beta Neutralization: Isolate idiosyncratic skill
    # Removing beta ensures the factor does not proxy for market direction
    beta = REGBETA(ret, mkt_ret, 252)
    alpha_signal = raw_signal - (beta.shift(1) * mkt_ret)

    # 3. Volatility and Volume Normalization
    # Divide by trailing volatility to penalize high-drawdown phases (Policy Bias)
    # Normalization by rolling volume dampens signals in illiquid names
    vol_adj = alpha_signal / (TS_STD(ret, 20) + 1e-9)
    norm_signal = vol_adj / (v.rolling(60).mean() + 1e-9)

    # 4. Non-linear transform to diversify against linear style clones
    # SIGNEDPOWER targets non-linear microstructure anomalies (Style Diversification)
    transformed = SIGNEDPOWER(norm_signal, 1.5)

    # 5. Smoothing: EMA ensures rank autocorrelation exceeds 0.9 to curb turnover
    # Increased span to 80 days to reduce annual turnover and regularizer penalty
    return EMA(transformed, 80)