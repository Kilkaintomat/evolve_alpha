from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, ZSCORE, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional operations
    # Using adj_close for momentum and ret for beta estimation
    close = panel['close'].unstack('secid')
    adj_close = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Idiosyncratic residual momentum component (20-day)
    # Isolates stock-specific return alpha from market-beta risk
    beta = REGBETA(ret, mkt_ret, 252)
    residual_ret = ret - beta.shift(1) * mkt_ret
    mom = residual_ret.rolling(20).mean()

    # 2. Macro-conditioned Amihud illiquidity factor (120-day window)
    # Captures liquidity risk premium sensitivity, conditioned by USDRUB trend impact
    amihud = (residual_ret.abs() / (value + 1e-9)).rolling(120).median()
    usdrub_trend = (usdrub / usdrub.shift(20)) - 1.0
    macro_liquidity = amihud * usdrub_trend

    # 3. Microstructure: Price-Volume Correlation
    # Conviction proxy: does volume coincide with price moves?
    price_ret = adj_close / adj_close.shift(1) - 1.0
    pv_conviction = TS_CORR(price_ret, value, 60)

    # 4. Composite Alpha Synthesis
    # ZSCORE ensures homogeneous contribution from momentum, liquidity, and volume
    raw_signal = ZSCORE(mom) + ZSCORE(macro_liquidity) + ZSCORE(pv_conviction)

    # 5. Dual-Layer Smoothing Cascade
    # Double EMA reduces signal churn, helping lower the turnover regularizer penalty
    # First layer captures shorter-term persistence, second layer enforces stability
    smooth_1 = EMA(raw_signal, 20)
    smooth_2 = EMA(smooth_1, 20)

    # Final cross-sectional normalization for ranking stability
    return ZSCORE(smooth_2)