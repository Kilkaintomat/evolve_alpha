from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market inputs for cross-sectional processing
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Faster Idiosyncratic Residual Trend
    # Reduced window to 20 to capture recent regime shifts instead of 63-day lag
    beta = REGBETA(ret, mkt, 20)
    res_ret = ret - beta.shift(1) * mkt
    # Mean-reverting signal on res_ret to capture mid-frequency reversals
    trend = res_ret.rolling(20).mean() / (res_ret.rolling(20).std() + 1e-9)

    # 2. Institutional Liquidity-Scaled VWAP Divergence
    # Rel_turnover helps identify when price pressure is driven by significant liquidity shocks
    rel_turnover = turnover / (turnover.rolling(60).mean() + 1e-9)
    v_pressure = (c - vwap) / (c + 1e-9)
    vol_adj_v_pressure = v_pressure * rel_turnover

    # 3. Dynamic Volatility Normalization
    # Faster volatility scaling using 20-day window to suppress signal in unstable regimes
    vol_norm = 1.0 / (TS_STD(res_ret, 20) + 1e-9)

    # 4. Multi-Component Alpha Synthesis
    # Additive blend to prevent signal washout, focused on high-frequency microstructure divergence
    raw_alpha = (0.4 * -RANK(trend) + 0.6 * rank_zscore(vol_adj_v_pressure)) * vol_norm

    # Final cross-sectional rank for orderly participation
    return RANK(raw_alpha)

def rank_zscore(df: pd.DataFrame) -> pd.DataFrame:
    # Helper to maintain cross-sectional consistency
    return ZSCORE(RANK(df))