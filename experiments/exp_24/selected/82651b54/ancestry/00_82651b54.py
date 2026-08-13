from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_MEAN, ZSCORE, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data unstacking for cross-sectional processing
    # Using adj_close for returns and turnover/volume for microstructure
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Responsive Beta-neutralization (30-day EWM)
    # Captures current market correlations more effectively than fixed windows
    beta = REGBETA(ret, mkt_ret, 30)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Refined Amihud liquidity-adjusted momentum penalty
    # Interacting with turnover helps filter out retail noise vs institutional liquidity
    amihud_score = res_ret / (v + 1e-9) * (1.0 + turnover)

    # 3. Volatility-of-Volatility dampener (Parkinson range stable filter)
    # Suppress unstable price paths, tightening clip to 2.0 to reduce signal noise
    parkinson = np.log(h / (l + 1e-9))**2
    vol_of_vol = parkinson.rolling(20).std()
    vol_dampener = 1.0 / (1.0 + ZSCORE(vol_of_vol).clip(0, 2))

    # 4. Falling Knife Penalty (Distance to 252-day high)
    # Avoids assets in prolonged corrections to improve Martin Recency
    rolling_max = TS_MAX(c, 252)
    dist_to_max = (c - rolling_max) / (rolling_max + 1e-9)
    momentum_filter = (1.0 + 0.5 * RANK(dist_to_max))

    # 5. Signal Synthesis
    # Multi-component blending to balance momentum, liquidity, and stability
    combined_signal = amihud_score * vol_dampener * momentum_filter

    # 6. Adaptive Smoothing
    # Increased to 126-bar EMA to reduce turnover and transaction costs
    smoothed_trend = EMA(combined_signal, 126)

    # Final cross-sectional rank for orderly long-only book participation
    return RANK(smoothed_trend)