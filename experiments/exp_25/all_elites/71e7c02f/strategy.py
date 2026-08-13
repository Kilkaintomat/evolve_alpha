from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, DECAYLINEAR, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core data for price-volume analysis
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Price-Volume Interplay: Correlation of returns and volume
    # Measures institutional pressure over a 60-day window
    # VROC captures the trend in flow intensity, improving on noisy raw liquidity ratios
    vroc = TS_CORR(ret, volume, 60)

    # 2. Residual Momentum: Capture long-term beta-residual trend
    # Residualizing returns helps isolate idiosyncratic performance from market noise
    beta = TS_CORR(ret, mkt, 252)
    residual_ret = ret - (beta * mkt)
    long_trend = DECAYLINEAR(residual_ret, 252)

    # 3. Composite Signal
    # Combine flow pressure with long-term residual trend
    # Use non-linear scaling (tanh) to bound the interactions and prevent outlier skew
    raw_alpha = np.tanh(ZSCORE(vroc)) * np.tanh(ZSCORE(long_trend))

    # 4. Persistence Optimization
    # Apply 252-day DECAYLINEAR to force rank stability and minimize turnover
    # This is critical to satisfy the <10x annual turnover requirement
    smoothed_alpha = DECAYLINEAR(raw_alpha, 252)

    # 5. Final cross-sectional ranking
    # RANKing ensures consistent cross-sectional exposure regardless of scale
    return RANK(smoothed_alpha)