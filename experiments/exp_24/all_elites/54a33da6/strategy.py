from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, ZSCORE, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and volume data
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    tr = panel['turnover'].unstack('secid')
    
    # 1. Responsive Beta-neutralization (30-day window)
    beta = REGBETA(ret, mkt_ret, 30)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Refined Amihud liquidity-adjusted momentum
    # Use cross-sectional impact normalization to capture liquidity premium
    impact = (v + 1e-9) / (tr + 1e-9)
    amihud = res_ret / (impact + 1e-9)
    amihud_score = ZSCORE(amihud)

    # 3. Dynamic Volatility Regime Gating (60-day window)
    # Suppress signal when volatility is high relative to its recent past
    parkinson = np.log(h / (l + 1e-9))**2
    vol = parkinson.rolling(60).mean().pow(0.5)
    vol_dampener = 1.0 / (1.0 + ZSCORE(vol))

    # 4. Trend Quality Filter (R-squared of 60-day return path)
    trend_qual = RSQUARE_T(ret, 60)

    # 5. Signal Synthesis
    # Combine liquidity-adjusted momentum with trend consistency and volatility gates
    raw_signal = amihud_score * vol_dampener * (0.5 + 0.5 * trend_qual)

    # 6. Adaptive Smoothing (120-bar EMA)
    # Extended window to stabilize the signal and reduce turnover penalty
    smoothed_trend = EMA(raw_signal, 120)

    # Final cross-sectional ranking
    return RANK(smoothed_trend)