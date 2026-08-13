from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, RSQUARE_T, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional operations
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # Parkinson volatility (20d) for responsive microstructure scaling
    # Uses high/low to capture intraday noise
    parkinson_vol = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(20).mean().pow(0.5) + 1e-6

    # Relative volume: rank-based to detect abnormal trading activity
    # Using rank reduces sensitivity to specific outliers compared to raw ratios
    med_turnover = turnover.rolling(60).median()
    rel_vol = RANK(turnover / (med_turnover + 1e-6))

    # Intraday pressure (c-o) normalized to isolate directional bias
    # Captures institutional demand imbalance relative to daily range
    intraday_pressure = (c - o) / (vol_adj + 1e-6)

    # Idiosyncratic component: Beta residual using 250d window
    # Using RANK of residual to neutralize extreme beta-estimation errors
    beta = REGBETA(ret, mkt, 250)
    residual = ret - beta.shift(1) * mkt
    res_rank = RANK(residual)

    # Dynamic trend consistency: use RSQUARE normalized by recent volatility
    # Confirms strength of the identified price movement
    trend_consistency = RSQUARE_T(c, 20) / (vol_adj + 1e-6)

    # Composite Alpha: Combine microstructure pressure, residual, and trend
    # Multiplicative interaction ensures signal only triggers when all conditions meet
    raw_signal = (intraday_pressure + ZSCORE(res_rank)) * rel_vol * trend_consistency
    
    # Temporal Smoothing: Extend decay to 60 bars to reduce churn
    # 60-bar window balances responsiveness with turnover regularizer penalty
    smoothed = DECAYLINEAR(raw_signal, 60)

    # Final cross-sectional rank for stable beta-neutral book construction
    return RANK(smoothed)