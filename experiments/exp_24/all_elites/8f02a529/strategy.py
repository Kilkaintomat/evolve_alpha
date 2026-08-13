from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_CORR, DECAYLINEAR, TS_MEAN, EMA
from seed_pools.ops import INDNEUTRALIZE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    sector = panel['sector'].unstack('secid')

    # Calculate microstructure price-VWAP deviation pressure
    # Use decay-weighted rolling std to adaptively normalize volatility across regimes
    price_diff = close - vwap
    vol_norm = DECAYLINEAR(price_diff.abs(), 20) + 1e-9
    vwap_pressure = price_diff / vol_norm

    # Calculate abnormal volume as a liquidity-pressure indicator
    # Captures significant trading interest independent of price movement
    avg_vol = TS_MEAN(vol, 60)
    abnormal_vol = (vol / (avg_vol + 1e-9)) - 1

    # Combine price-pressure with liquidity-adjusted volume signal
    # Use INDNEUTRALIZE to ensure signal is idiosyncratic to sector-specific moves
    raw_signal = INDNEUTRALIZE(vwap_pressure * abnormal_vol, sector)

    # Apply EMA smoothing to reduce signal turnover and stabilize rank order
    # The 30-bar window balances responsiveness with execution cost constraints
    smoothed_signal = EMA(raw_signal, 30)

    # Return the cross-sectional rank of the finalized signal
    return RANK(smoothed_signal)