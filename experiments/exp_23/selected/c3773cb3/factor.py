from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract required fields: adjusted close and vwap for divergence analysis
    adj_c = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Calculate divergence of price from VWAP. Positive means price is above VWAP (relative strength)
    divergence = (adj_c - vwap) / adj_c

    # Use a 30-day exponential decay window instead of 60-day mean to capture more recent price action
    # This reduces signal lag and improves the decay horizon.
    decayed_divergence = DECAYLINEAR(divergence, 30)

    # Calculate volatility of returns over 20 bars to scale the signal
    # This prevents the factor from taking large positions during high volatility regimes
    ret = panel['ret'].unstack('secid')
    vol = TS_STD(ret, 20)

    # Normalize the divergence by volatility to dampen noisy signals
    # We add a small epsilon to avoid division by zero
    signal = decayed_divergence / (vol + 1e-6)

    # Return the wide signal matrix
    return signal