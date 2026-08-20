from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Residual Momentum: Use a 120-day beta for faster adaptation to regime shifts
    beta = REGBETA(ret, mkt_ret, 120)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. Liquidity Shock: Amihud deviation from 252-day mean to capture liquidity surprises
    amihud = (resid_ret.abs() / (value + 1e-6))
    amihud_mean = amihud.rolling(252).mean()
    liq_shock = amihud / (amihud_mean + 1e-9)

    # 3. Enhanced Risk-Dampening: Power-scaled Parkinson volatility penalty
    # Square root transformation sharpens the penalty for extreme volatility regimes
    log_range = np.log(h / (l + 1e-9))
    parkinson_vol = (log_range**2).rolling(60).mean().pow(0.5)
    vol_dampener = 1.0 / (1.0 + parkinson_vol.pow(0.5))

    # 4. Integrate Mechanism: Interaction of idiosyncratic trend and liquidity shocks
    # Liquidity shock acts as a filter on the persistence of trend momentum
    raw_signal = resid_ret * np.log(liq_shock + 1.0) * vol_dampener

    # 5. Smoothing: 60-day EMA reduces signal turn while maintaining recency
    # Aligns with structural market information and respects turn regularizer
    smoothed_signal = EMA(raw_signal, span=60)

    # Return RANK to ensure cross-sectional stationarity for B2 projection
    return RANK(smoothed_signal)