from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Idiosyncratic Alpha: Beta-neutral residual return
    # Standard residual return calculation to remove beta exposure
    beta = REGBETA(ret, mkt_ret, 252)
    residual_ret = ret - beta.shift(1) * mkt_ret

    # 2. Intraday Pressure: Proximity to VWAP
    # Captures mean-reversion pressure from execution flows
    pressure = (close / (vwap + 1e-9)) - 1

    # 3. Liquidity: Amihud illiquidity proxy
    # Use median to avoid outliers, providing a stable liquidity measure
    illiquidity = (residual_ret.abs() / (value + 1e-9)).rolling(60).median()

    # 4. Volatility Normalization: tanh scaling
    # Tanh bounds the volatility impact to avoid extreme denominator effects
    vol_20 = TS_STD(ret, 20)
    norm_vol = np.tanh(vol_20 * 10)

    # 5. Combined Alpha Factor: Momentum + Microstructure
    # Momentum (residual) combined with mean-reversion (pressure), weighted by liquidity conviction
    momentum = residual_ret.rolling(20).mean()
    raw_signal = (ZSCORE(momentum) - ZSCORE(pressure)) * illiquidity / (norm_vol + 1e-6)

    # 6. Smoothing: 30-day EMA for persistence
    # 30-day EMA strikes a balance between reactivity (improving IC) and turnover (cost control)
    return ZSCORE(EMA(raw_signal, 30))