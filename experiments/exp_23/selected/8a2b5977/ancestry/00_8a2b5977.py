from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking liquid data for cross-sectional operations
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = c.pct_change(fill_method=None)

    # Calculate liquidity-adjusted volatility regime
    # Using rolling standard deviation of returns as a proxy for volatility
    # min_periods=10 ensures we start generating signals only after sufficient data
    vol_regime = TS_STD(ret, 20)

    # Calculate relative volume ratio to identify abnormal liquidity activity
    # Abnormal volume often precedes regime shifts or trend reversals
    vol_ratio = v / v.rolling(20, min_periods=10).mean()

    # Construct a liquidity-conditioned signal
    # We bias the signal by volume to highlight high-conviction trends,
    # and utilize the volatility regime to de-weight high-risk, unstable periods
    # Adding 1e-6 epsilon to prevent division issues
    signal = vol_ratio / (vol_regime + 1e-6)

    # Apply DECAYLINEAR smoothing to enhance signal persistence and reduce turnover
    # 60-day window chosen to balance information horizon with noise reduction
    smoothed = DECAYLINEAR(signal, 60)

    # Final ranking across the cross-section to ensure stationarity
    # This creates a robust signal suitable for long-only book ranking
    return RANK(smoothed)