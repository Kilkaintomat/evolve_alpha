from __future__ import annotations
import pandas as pd
from helper import SHIFT, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary data fields from the panel
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    # Calculate 20-day price momentum
    momentum = c - SHIFT(c, 20)
    # Normalize by average volume to account for liquidity differences
    avg_vol = TS_MEAN(v, 20)
    # Compute price movement relative to volume, penalizing low-volume price spikes
    vol_adj_momentum = momentum / (avg_vol + 1e-9)
    # Scale by trailing volatility to dampen signals in high-volatility regimes
    # Using 20-day window for consistency with momentum horizon
    volatility = TS_STD(panel['ret'].unstack('secid'), 20)
    factor = vol_adj_momentum / (volatility + 1e-9)
    return factor