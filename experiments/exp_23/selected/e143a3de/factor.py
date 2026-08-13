from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_STD, DECAYLINEAR, REGBETA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Parkinson Volatility: Capture intraday price range as a proxy for microstructure risk
    # Squaring the log-range is a more efficient estimator of volatility than closing returns
    parkinson = np.log(h / (l + 1e-9))**2
    vol_parkinson = parkinson.rolling(20, min_periods=10).mean()

    # Relative Volume: identify abnormal liquidity spikes
    # Normalized by 20-day mean to focus on recent liquidity shocks
    vol_ratio = v / (v.rolling(20, min_periods=10).mean() + 1e-9)

    # Combine into a liquidity- microstructure signal
    # We prioritize stocks with extreme range relative to their normalized volume
    raw_signal = vol_ratio / (np.sqrt(vol_parkinson) + 1e-6)

    # Orthogonalize against market beta to remove market-wide style exposure
    # This addresses the poor b2 performance by forcing alpha to be idiosyncratic
    beta = REGBETA(raw_signal, mkt, 252)
    residual = raw_signal - beta.shift(1) * mkt

    # Decay smoothing: Lowered window to 30 to improve signal responsiveness
    # This addresses the excessive smoothness (autocorr=0.994) of the parent
    smoothed = DECAYLINEAR(residual, 30)

    # Final cross-sectional ranking to ensure stationarity and long-only suitability
    return RANK(smoothed)