from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components for volume-weighted price dynamics
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    # Calculate volume-weighted price to capture microstructure intensity
    vol_w = v / TS_MEAN(v, 20)
    vw_c = c * vol_w
    # Apply linear decay to the series to dampen turnover and noise
    # DECAYLINEAR (20 bars) replaces simple mean for better signal persistence
    trend = DECAYLINEAR(vw_c, 20)
    # Normalization by local volatility to ensure cross-sectional stability
    # Using a 20-bar rolling volatility to capture regime-dependent scaling
    volatility_scale = TS_MEAN(np.abs(c - trend), 20)
    # Return raw signal adjusted for relative volume-price intensity
    # Adding a epsilon term to ensure stability in low-volatility regimes
    return (c - trend) / (volatility_scale + 1e-6)