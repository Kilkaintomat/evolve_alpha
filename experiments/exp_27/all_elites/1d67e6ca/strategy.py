from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Regime-conditioned momentum: Overnight/Intraday drift
    # We use market trend to weight the sentiment, increasing conviction in directional regimes
    gap = (open_p / close.shift(1)) - 1
    intraday = (close / open_p) - 1
    regime_sign = np.sign(mkt_ret.rolling(5).mean())
    micro_momentum = (gap + intraday) * regime_sign

    # 2. Stability normalization: 60-day rolling standard deviation
    # Replaced Parkinson range with a more stable, longer-term vol estimator
    # to prevent noise-driven rank-flipping
    vol_norm = TS_STD(close.pct_change(), 60)
    raw_signal = micro_momentum / (vol_norm + 1e-6)

    # 3. Aggressive Turnover Regularization
    # Increased smoothing window to 60-bar DECAYLINEAR to target lower churn
    # and improve the Martin ratio by minimizing the turnover penalty
    smoothed = DECAYLINEAR(raw_signal, 60)

    # FINAL: Uniform cross-sectional rank for beta-neutral book stability
    # ZSCORE is often unstable with outliers; RANK is more robust for long-short construction
    return RANK(smoothed)