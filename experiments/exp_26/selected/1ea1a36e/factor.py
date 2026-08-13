from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Idiosyncratic Momentum
    beta = REGBETA(ret, mkt_ret, 252)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. Parkinson Range Volatility: Idiosyncratic risk penalty
    # Penalizes stocks with wide intraday ranges relative to their trend
    parkinson = (np.log(h / (l + 1e-9))**2).rolling(20).mean()
    vol_penalty = 1.0 / (1.0 + parkinson)

    # 3. Amihud Liquidity Proxy
    # Capture liquidity risk premiums with 60d median to remain robust
    amihud = (resid_ret.abs() / (value + 1e-6)).rolling(60).median()

    # 4. Multi-Factor Regime Gate
    # Faster USDRUB trend capture to improve regime-adaptation
    usr_trend = (usdrub / usdrub.shift(10)) - 1
    regime_gate = 1.0 / (1.0 + usr_trend.abs().rolling(20).mean())

    # 5. Composite Alpha
    # Multiplicative interaction to capture non-linear structural risks
    raw_signal = resid_ret * amihud * regime_gate * vol_penalty

    # 6. Adaptive Smoothing
    # Use 80-day EMA to balance noise reduction and signal responsiveness
    smoothed_signal = EMA(raw_signal, span=80)

    # 7. Final ranking for robust cross-sectional ordering
    return RANK(smoothed_signal)