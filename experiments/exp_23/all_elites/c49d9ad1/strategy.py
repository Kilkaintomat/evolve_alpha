from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, RANK, DECAYLINEAR, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and context data
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Beta-residualization to isolate idiosyncratic returns (252-bar estimation)
    # Ensures the signal is not just market beta exposure.
    beta = REGBETA(ret, mkt, 252)
    resid_ret = ret - beta.shift(1) * mkt

    # 2. Momentum calculation on residual returns (30-day window)
    # Captures persistence in stock-specific performance.
    momentum = resid_ret.rolling(30).mean()

    # 3. Structural macro-weighting: BRENT returns act as a regime-proxy.
    # Using log-difference of Brent to condition the momentum signal.
    brent_ret = np.log(brent / brent.shift(1))
    conditioned_momentum = momentum * brent_ret.ewm(span=20).mean()

    # 4. Volatility-normalized range: (High-Low)/Close as a proxy for microstructure range.
    # Normalizing by volatility prevents over-reaction to small-range noise.
    range_proxy = (h - l) / (c + 1e-9)
    signal = conditioned_momentum / (range_proxy.rolling(20).mean() + 1e-9)

    # 5. Apply 120-bar DECAYLINEAR window to smooth signal and reduce turnover.
    # This directly addresses the high turnover penalty (signal_turnover_ann > 70).
    smoothed = DECAYLINEAR(signal, 120)

    # 6. Final cross-sectional Zscore for relative ranking.
    # Standardizing across the cross-section (50 names) maintains stability.
    return ZSCORE(smoothed)