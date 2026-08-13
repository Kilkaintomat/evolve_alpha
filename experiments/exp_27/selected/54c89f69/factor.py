from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, RSQUARE_T, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for factor calculation
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Parkinson range for responsive intraday volatility scaling
    # Using the standard Parkinson formula to normalize intraday pressure
    log_range = np.log(h / (l + 1e-9))**2
    parkinson_vol = (log_range / (4 * np.log(2))).rolling(20).mean().pow(0.5) + 1e-9

    # 2. Intraday pressure signal (c-o) normalized by volatility
    # Captures intraday price discovery dynamics, common in short-term anomalies
    intraday_pressure = (c - o) / (parkinson_vol + 1e-6)

    # 3. Liquidity-gated trend consistency
    # Use RSQUARE_T to measure trend strength, scaled by volatility to filter noise
    # High-quality trends in high-volatility environments are likely to persist
    trend_consistency = RSQUARE_T(c, 20) / (parkinson_vol + 1e-6)

    # 4. Idiosyncratic component: Beta residual (250-bar)
    # Residuals provide the cross-sectional alpha for the beta-neutral book
    beta = REGBETA(ret, mkt, 250)
    residual = ret - beta.shift(1) * mkt

    # 5. Composite Alpha construction
    # Interaction of intraday pressure and trend consistency filters out low-signal setups
    raw_signal = (intraday_pressure + ZSCORE(residual)) * trend_consistency

    # 6. Temporal smoothing (15-day DECAYLINEAR)
    # Reduces churn observed in 60-day EMA approaches
    smoothed = DECAYLINEAR(raw_signal, 15)

    # 7. Final cross-sectional ranking
    # RANK ensures stability for the beta-neutral projection engine
    return RANK(smoothed)