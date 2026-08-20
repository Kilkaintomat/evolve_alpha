from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, ZSCORE, COVARIANCE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing across the cross-section
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioned Residual Momentum: 252d lookback for stability
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    # Use 60d EMA of USDRUB pct change to condition regime
    usd_trend = EMA(usdrub.pct_change(20), 60)
    trend = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9)) * np.sign(usd_trend)

    # 2. Market Lead-Lag: COVARIANCE with lagged market to capture slow diffusion
    lead_lag = RANK(COVARIANCE(ret, mkt_ret.shift(1), 60))

    # 3. Overnight Gap: Sentiment signal scaled by relative volume to avoid noise
    gap = (o / c.shift(1)) - 1.0
    rel_vol = vol / TS_MEAN(vol, 60).replace(0.0, np.nan)
    overnight = RANK(gap) * RANK(rel_vol)

    # 4. Parkinson Volatility: Aligned to 252d for structural consistency
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_z = ZSCORE(EMA(park, 252))

    # 5. Amihud Divergence: 60d lookback for faster microstructure adaptation
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_diverg = RANK(amihud - TS_MEAN(amihud, 60))

    # 6. Composite construction: Additive combination with adaptive damping
    # Damping is adaptive to volatility regime to protect position sizing
    raw_signal = (0.4 * trend + 0.3 * lead_lag + 0.2 * overnight - 0.1 * amihud_diverg) / (1.0 + 0.5 * vol_z)

    # 7. Final Decay smoothing: 40-bar decay ensures ranking stability and reduces turnover
    return RANK(DECAYLINEAR(raw_signal, 40))