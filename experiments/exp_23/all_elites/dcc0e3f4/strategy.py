from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, DECAYLINEAR, ZSCORE, DELTA, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input data for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    prev_c = c.shift(1)

    # Parkinson range volatility as a robust microstructure risk proxy
    # Captures intraday dispersion relative to the price range, less noise than turnover
    pk_range = np.log(h / (l + 1e-9)) ** 2
    pk_vol = TS_MEAN(pk_range, 20)

    # Microstructure anomaly: Overnight gap to capture opening drift
    overnight_gap = (o / prev_c) - 1

    # Idiosyncratic momentum using a 20-day window
    momentum = (c / c.shift(20)) - 1

    # Combine momentum and gap, then scale by the inverse of Parkinson volatility
    # This penalizes stocks with unstable price discovery regimes
    raw_signal = (momentum + overnight_gap) / (pk_vol + 1e-9)

    # Macro-conditioning: use USDRUB trend to modulate directional tilt
    # This introduces regime-awareness based on currency volatility
    usdrub = panel['usdrub'].unstack('secid')
    fx_trend = TS_MEAN(DELTA(usdrub, 1), 20)
    conditioned_signal = raw_signal * np.sign(fx_trend)

    # Smooth the signal with a 30-bar DECAYLINEAR window to reduce turnover
    # Longer window aligns with latent rank autocorrelation observed in lineage
    smoothed_signal = DECAYLINEAR(conditioned_signal, 30)

    # Final cross-sectional ranking to standardize weight and prepare for long-only book
    return RANK(smoothed_signal)