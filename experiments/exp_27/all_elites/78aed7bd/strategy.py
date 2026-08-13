from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, ZSCORE, DECAYLINEAR, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives with alignment for cross-sectional operations
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Institutional Flow Proxy: Beta-residualized return-turnover correlation
    # 15-day window keeps responsiveness to recent institutional shifts
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret
    flow = CORR(resid_ret, val, 15)

    # 2. Intraday Microstructure: VWAP Pressure
    # Normalized deviation from vwap captures short-term relative pricing pressure
    pressure = (close - vwap) / (close + 1e-9)

    # 3. Path Quality: Parkinson Range Volatility
    # Used to condition the flow signal; helps distinguish accumulation from high-vol noise
    parkinson = (np.log(high / low + 1e-9)**2) / (4 * np.log(2))
    vol_cond = TS_MEAN(parkinson, 20)

    # 4. Amihud illiquidity shock proxy
    # Normalized to handle regime-dependent liquidity demand and dampen outliers
    amihud = (resid_ret.abs() / (turnover + 1e-9)) / (vol_cond + 1e-9)

    # 5. Non-linear Composite construction
    # Captures regime-dependent dynamics by conditioning flow direction with pressure
    # and dampening by illiquidity volatility
    raw_signal = (pressure * np.sign(flow)) + (RANK(flow) / (1 + amihud))

    # 6. Temporal Smoothing: 75-bar decay
    # Increased window to 75 to reduce turnover and align with institutional holding periods
    smoothed = DECAYLINEAR(raw_signal, 75)

    # Final ZSCORE transformation preserves relative ranking for beta-neutral projection
    return ZSCORE(smoothed)