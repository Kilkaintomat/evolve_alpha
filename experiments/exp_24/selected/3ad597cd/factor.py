from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional processing
    # Using adj_close for returns and volume for liquidity metrics
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    shares = (panel['volume'] / panel['turnover']).unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Idiosyncratic return extraction (Beta-neutrality)
    # 63-day window provides a balanced regime-aware beta estimate
    beta = REGBETA(ret, mkt_ret, 63)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Amihud liquidity-adjusted momentum
    # Use turnover ratio to capture relative price impact of volume
    turnover_ratio = (v / (shares + 1e-9)).clip(1e-9, 1.0)
    amihud_score = idiosyncratic_ret / (turnover_ratio + 1e-9)

    # 3. Abnormal volume component to capture microstructure flow
    # Helps differentiate from pure momentum by identifying accumulation/distribution
    abn_vol = v / TS_MEAN(v, 60)
    combined_signal = amihud_score * (1.0 + RANK(abn_vol))

    # 4. Structural Trend Signal with adaptive smoothing
    # Using 63-bar EMA for better recency-weighting than 120-bar DECAYLINEAR
    smoothed_trend = EMA(combined_signal, 63)

    # Final cross-sectional rank for long-only book participation
    # RANK ensures cross-sectional consistency and coverage
    return RANK(smoothed_trend)