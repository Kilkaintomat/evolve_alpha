from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs to wide format (begin x secid)
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    tr = panel['turnover'].unstack('secid')
    dy = panel['div_yield'].unstack('secid')

    # 1. Responsive Beta-neutralization (30-day EWM to capture recent market correlation)
    beta = REGBETA(ret, mkt_ret, 30)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Enhanced Amihud liquidity-adjusted momentum
    # Use relative turnover (tr / median) to standardize liquidity signals across regimes
    tr_med = tr.rolling(60).median() + 1e-9
    rel_tr = tr / tr_med
    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(rel_tr))

    # 3. Volatility-of-Volatility dampener (Parkinson range stable filter)
    # Suppress unstable price paths using a continuous sigmoid; use RANK for robustness
    parkinson = np.log(h / (l + 1e-9))**2
    vol_of_vol = parkinson.rolling(20).std()
    # Using rank-based sigmoid to map noise metrics to a stable [0, 1] range
    vol_dampener = 1.0 / (1.0 + np.exp(RANK(vol_of_vol) * 5.0 - 2.5))

    # 4. Dividend Seasonality Anchor
    # Uses 60-day relative yield to reduce style correlation with pure momentum
    div_anchor = dy / (dy.rolling(60).mean() + 1e-9)

    # 5. Signal Synthesis
    # Multi-component blending to balance momentum, liquidity, and volatility stability
    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor))

    # 6. Adaptive Smoothing (120-bar EMA)
    # Shifted to 120-bars to improve recency-weighted RankICIR and reduce signal inertia/turnover
    smoothed_trend = EMA(combined_signal, 120)

    # Final cross-sectional rank for orderly long-only book participation
    return RANK(smoothed_trend)