from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input fields to (begin x secid) for vectorization
    c = panel['adj_close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure Signal: Amihud-style liquidity friction
    # Use a median-based floor to prevent spikes in low-volume regimes
    illiquidity = (np.log(h / (l + 1e-9))) / (vol + vol.rolling(60).median() * 0.01 + 1e-9)

    # 2. Adaptive Volatility Scaling
    # Parkinson range volatility (20-day) captures trend-consistency
    range_vol = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()

    # 3. Residual Performance with Multi-scale Beta
    # A blend of short-term (20d) and long-term (120d) beta to isolate idiosyncratic alpha
    beta_short = REGBETA(ret, mkt, 20)
    beta_long = REGBETA(ret, mkt, 120)
    beta = (beta_short + beta_long) / 2.0
    res_ret = ret - beta.shift(1) * mkt

    # 4. Signal Synthesis: Combining liquidity frictions with idiosyncratic returns
    # Applying DECAYLINEAR for recency-focused information horizon
    liquidity_factor = DECAYLINEAR(-1 * ZSCORE(illiquidity), 30)
    alpha_factor = DECAYLINEAR(ZSCORE(res_ret), 30)
    
    # Combined signal normalized by range volatility to dampen noise
    raw_signal = (liquidity_factor + alpha_factor) / (range_vol + 1e-6)

    # 5. Smoothing and Turnover Control
    # 30-day EMA provides faster adaptation while still keeping churn manageable
    smoothed = EMA(raw_signal, 30)

    # Final cross-sectional rank for long-only book construction
    return RANK(smoothed)