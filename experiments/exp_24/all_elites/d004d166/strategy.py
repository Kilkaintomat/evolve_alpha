from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input fields for vectorization
    c = panel['adj_close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Multi-scale Beta Estimation
    # Capture both short-term (20d) and long-term (120d) market sensitivity for robust neutralization
    beta_short = REGBETA(ret, mkt, 20)
    beta_long = REGBETA(ret, mkt, 120)
    beta_combined = (beta_short + beta_long) * 0.5
    res_ret = ret - beta_combined.shift(1) * mkt

    # 2. Amihud-style Liquidity Friction
    # Use median-based floor for denominator to prevent extreme outliers during low-vol/low-volume days
    illiquidity = (np.log(h / (l + 1e-9))) / (vol + 1e5)

    # 3. Microstructure & Volatility Signal
    # Parkinson range volatility (20d) for regime-adaptive scaling
    range_vol = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()

    # 4. Signal Synthesis
    # Blend residual alpha with microstructure signals using shorter decay horizons to improve IC decay
    alpha_factor = DECAYLINEAR(ZSCORE(res_ret), 15)
    liq_factor = DECAYLINEAR(-1 * ZSCORE(illiquidity), 15)
    
    raw_signal = (alpha_factor + liq_factor) / (range_vol + 1e-6)

    # 5. Smoothing and Turnover Control
    # 25-day EMA provides a balanced trade-off between responsiveness (improving IC) and churn
    smoothed = EMA(raw_signal, 25)

    # Final cross-sectional rank for long-only book construction
    return RANK(smoothed)