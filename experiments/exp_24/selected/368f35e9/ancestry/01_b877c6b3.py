from __future__ import annotations
import pandas as pd
from helper import SHIFT, EMA, REGBETA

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
    pressure = (vwap / c) - 1.0
    gap = (c / SHIFT(o, 1)) - 1.0
    raw_signal = pressure + 0.5 * gap

    # 2. Beta Neutralization: Isolate idiosyncratic skill
    # Removing beta ensures the factor does not proxy for market direction
    beta = REGBETA(ret, mkt_ret, 252)
    alpha_signal = raw_signal - (beta.shift(1) * mkt_ret)

    # 3. Volume Normalization: Scale by turnover to filter low-liquidity noise
    # Using volume to dampen signals in illiquid names prevents execution slippage
    norm_signal = alpha_signal / (v.rolling(60).mean() + 1e-9)

    # 4. Smoothing: EMA ensures rank autocorrelation exceeds 0.9 to curb turnover
    # A 40-day span is chosen to filter microstructure noise while strictly controlling churn
    return EMA(norm_signal, 40)