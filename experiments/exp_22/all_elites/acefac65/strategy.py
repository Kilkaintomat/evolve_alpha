from __future__ import annotations
import numpy as np
import pandas as pd
from helper import TS_SUM, RANK, REGBETA, EMA, DECAYLINEAR, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack required market context for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    v = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Volume Pressure: Ratio of volume on up-moves vs down-moves over 60 days
    up_v = v.where(c > prev_c, 0.0)
    dn_v = v.where(c <= prev_c, 0.0)
    pressure = TS_SUM(up_v, 60) / (TS_SUM(dn_v, 60) + 1e-9)
    pressure_decayed = DECAYLINEAR(pressure, 60)

    # 2. Overnight Info: Capture microstructure gap vs intraday move
    # Use SIGN to prevent extreme noise outliers from dominating the cross-section
    intra_move = (c - o).abs() + 1e-9
    gap_signal = np.sign((o - prev_c) / intra_move)

    # 3. Liquidity Conviction: Identify abnormal volume/turnover cycles
    # Down-weight stocks with low relative liquidity to avoid noise-driven alpha
    liq_multiplier = turnover / TS_MEAN(turnover, 20).replace(0, np.nan)

    # 4. Volatility Normalization: Parkinson range over 60 days
    log_range = (h / l).apply(np.log)**2
    parkinson = log_range.rolling(60).mean()**0.5

    # Combine the mechanisms
    raw_signal = (pressure_decayed * (1.0 + gap_signal)) / (parkinson.replace(0, 1e-9)) * liq_multiplier

    # 5. Beta-Residualization: Use 20-day window for responsive idiosyncratic risk capture
    beta = REGBETA(ret, mkt_ret, 20)
    residual_signal = raw_signal - beta.shift(1) * mkt_ret

    # 6. Smoothing: Apply 40-day EMA to reduce turnover regularizer penalty
    # This enforces slow-churn ranking, improving fitness and Martin Recency
    smoothed_factor = EMA(residual_signal, 40)

    return RANK(ZSCORE(smoothed_factor))