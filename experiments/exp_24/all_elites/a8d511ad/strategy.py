from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, TS_MEAN, TS_STD, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Residual Momentum: Capture stock performance relative to market beta
    # Extended 120-bar beta window for stable risk adjustment
    beta = REGBETA(ret, mkt, 120)
    res_ret = ret - beta.shift(1) * mkt

    # 2. Liquidity Anomaly: Capture abnormal turnover as a proxy for liquidity-driven price movement
    # Normalized by 20-day mean to identify shifts in participation
    abnormal_turnover = turnover / (TS_MEAN(turnover, 20) + 1e-9)

    # 3. Volatility Normalization: Parkinson volatility range dampener
    # Reduces sensitivity to extreme intraday volatility spikes
    parkinson = (np.log((h / (l + 1e-9)).clip(1, 10))**2).rolling(60).mean()
    vol_dampener = 1.0 / (1.0 + RANK(parkinson))

    # 4. Regime Filter: Market volatility-conditioned trend mask
    # Use market-wide standard deviation to scale participation
    mkt_vol = TS_STD(mkt, 60) + 1e-9
    regime_mask = np.tanh(2.0 * mkt.rolling(60).mean() / mkt_vol)

    # 5. Signal Synthesis: Blend momentum, liquidity, and volatility dampening
    # Use 0.5/0.5 weighting to balance price trend and turnover anomalies
    raw_signal = (0.5 * RANK(res_ret) + 0.5 * RANK(abnormal_turnover)) * vol_dampener

    # 6. Persistence Smoothing: Dual-scale DECAYLINEAR to enforce long-term signal decay
    # Longer windows minimize churn and satisfy the turnover regularizer requirements
    smoothed_signal = (0.5 * DECAYLINEAR(raw_signal, 360) + 0.5 * DECAYLINEAR(raw_signal, 720)) * regime_mask

    # Return final rank for cross-sectional participation
    return RANK(smoothed_signal)