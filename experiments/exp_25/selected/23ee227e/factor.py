from __future__ import annotations
import pandas as pd
from helper import SHIFT, TS_STD, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input data for cross-sectional operations.
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['turnover'].unstack('secid')

    # Calculate volume-weighted price trend using a 60-day DECAYLINEAR window.
    # This smooths the signal and reduces turnover compared to raw 20-day shifts.
    price_diff = c - SHIFT(c, 20)
    volume_trend = DECAYLINEAR(v * price_diff, 60)

    # Parkinson range volatility as a proxy for microstructure dynamics.
    # Scaling by turnover captures the liquidity premium in vol-of-vol.
    range_vol = ((h - l) / c)**2
    micro_vol = DECAYLINEAR(range_vol * v, 60)

    # Combine signals: volume-weighted trend minus liquidity-scaled range vol.
    # This combination tilts toward names with strong trends but low liquidity-adjusted volatility.
    combined = volume_trend / (micro_vol + 1e-9)

    # Rank across cross-section to standardize and stabilize signals.
    # Rank is robust to outliers and cross-sectional skewness.
    return RANK(combined)