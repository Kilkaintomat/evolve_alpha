from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data unstacking for cross-sectional processing
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    dy = panel['div_yield'].unstack('secid')
    tr = panel['turnover'].unstack('secid')

    # 1. Responsive Beta-neutralization (30-day EWM to capture recent correlation)
    beta = REGBETA(ret, mkt_ret, 30)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Refined Amihud liquidity-adjusted momentum
    # Interaction with turnover (tr) helps distinguish between retail and institutional activity levels
    amihud_score = res_ret / (v * (tr + 1e-9) + 1e-9)

    # 3. Volatility-of-Volatility dampener (Parkinson range stable filter)
    # ZSCORE clipping used to suppress extreme noise outliers
    parkinson = np.log(h / (l + 1e-9))**2
    vol_of_vol = parkinson.rolling(20).std()
    vol_dampener = 1.0 / (1.0 + ZSCORE(vol_of_vol).clip(0, 2))

    # 4. Dividend Seasonality Anchor
    # Using 252-day lookback to capture annual structural dividend cycles rather than short-term noise
    div_anchor = dy / (dy.rolling(252).mean() + 1e-9)

    # 5. Signal Synthesis
    # Blending residuals, liquidity-adjusted momentum, and structural anchors
    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor))

    # 6. Adaptive Smoothing
    # Extracted from 63 to 126 to decrease turnover and improve fitness via regularizer reduction
    smoothed_trend = EMA(combined_signal, 126)

    # Final cross-sectional rank for orderly long-only book participation
    return RANK(smoothed_trend)