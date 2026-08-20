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

    # 1. Microstructure Signal: Dynamic liquidity friction
    # Use dynamic volatility-adjusted floor to handle regime-dependent liquidity
    vol_mean = vol.rolling(60).mean()
    illiquidity = (np.log(h / (l + 1e-9))) / (vol + vol_mean * 0.05 + 1e-9)

    # 2. Adaptive Volatility Scaling: Parkinson range volatility (20-day)
    range_vol = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()

    # 3. Residual Performance with Multi-scale Beta
    # Isolate idiosyncratic alpha by removing market beta with a robust blend
    beta_short = REGBETA(ret, mkt, 20)
    beta_long = REGBETA(ret, mkt, 120)
    beta = (beta_short + beta_long) / 2.0
    res_ret = ret - beta.shift(1) * mkt

    # Apply non-linear power to residuals to capture momentum convexity
    # This helps distinguish high-conviction idiosyncratic moves
    res_ret_convex = np.sign(res_ret) * np.abs(res_ret)**1.5

    # 4. Signal Synthesis: Combining liquidity frictions with non-linear idiosyncratic returns
    # Applying DECAYLINEAR to prioritize recent market information
    liquidity_factor = DECAYLINEAR(-1 * ZSCORE(illiquidity), 30)
    alpha_factor = DECAYLINEAR(ZSCORE(res_ret_convex), 30)
    
    # Combined signal normalized by range volatility to dampen noise
    raw_signal = (liquidity_factor + alpha_factor) / (range_vol + 1e-6)

    # 5. Smoothing and Turnover Control
    # EMA 30 balances signal persistence and responsiveness to recent regime changes
    smoothed = EMA(raw_signal, 30)

    # Final cross-sectional rank for long-only book construction
    return RANK(smoothed)