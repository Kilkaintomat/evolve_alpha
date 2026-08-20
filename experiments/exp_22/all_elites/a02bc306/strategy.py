from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, ZSCORE, COVARIANCE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing across the cross-section
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioned Residual Momentum: 252d beta for structural stability
    # Conditioned on USDRUB 60d trend to capture regime-persistence
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    usd_trend = EMA(usdrub.pct_change(20), 20)
    trend = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9)) * np.sign(usd_trend)

    # 2. Market Lead-Lag: COVARIANCE with lagged market to capture slow information diffusion
    lead_lag = RANK(COVARIANCE(ret, mkt_ret.shift(1), 20))

    # 3. Parkinson Volatility Normalization: Aligned to 252d for consistency with trend window
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_z = ZSCORE(EMA(park, 252))

    # 4. Amihud Divergence: 252d lookback for stable liquidity pressure identification
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_diverg = RANK(amihud - TS_MEAN(amihud, 252))

    # 5. Composite signal construction: Weighting trend, lead-lag, and liquidity frictions
    # Damped by normalized volatility Z-score to penalize high-volatility regimes
    raw_signal = (0.5 * trend + 0.3 * lead_lag - 0.2 * amihud_diverg) / (1.0 + 0.3 * vol_z)

    # Final cross-sectional ranking
    return RANK(raw_signal)