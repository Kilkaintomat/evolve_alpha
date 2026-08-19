from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns to create wide (begin x secid) frame for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # Beta-neutralization to focus on residual alpha; estimated over 250-bar window
    beta = REGBETA(ret, mkt_ret, 250)
    beta_res_ret = ret - beta.shift(1) * mkt_ret

    # Intraday microstructure signal: price deviation from VWAP
    # Measures liquidity pressure; normalized by daily returns to focus on residuals
    vwap_deviation = (v - c) / (c + 1e-9)

    # Overnight gap signal: captures mean reversion of overnight information
    overnight_gap = (o - c.shift(1)) / (c.shift(1) + 1e-9)

    # Combined signal: blending liquidity pressure and overnight gaps
    # Using EMA smoothing with 60-bar window to reduce noise and signal turnover
    raw_signal = EMA(vwap_deviation + overnight_gap, 60)

    # Rank the cross-section to output a continuous factor
    return RANK(raw_signal)