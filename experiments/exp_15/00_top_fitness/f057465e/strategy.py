from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, REGBETA, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data fields for vectorized operations
    adj_close = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Beta-neutralize returns to capture idiosyncratic strength
    # Using a 60-bar window provides a balance between responsiveness and stability
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. Path quality: Trend consistency of the idiosyncratic return path
    # RSQUARE_T measures how linearly the cumulative residual path trends over time
    # This serves as a 'slow-moving' momentum factor, replacing volatile microstructure
    path_quality = RSQUARE_T(resid_ret.cumsum(), 120)

    # 3. Smoothing for turnover reduction
    # DECAYLINEAR over 250 bars enforces the 'slow and smooth' requirement, reducing churn
    smoothed_signal = DECAYLINEAR(path_quality, 250)

    # 4. Final cross-sectional rank scaling
    # RANK is robust to outliers and ensures a smooth, consistent book distribution
    return RANK(smoothed_signal)