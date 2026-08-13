from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE, TS_RANK, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to wide format; use adj_close for returns and vwap for microstructure
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = np.log(c / c.shift(1))
    tv = panel['turnover'].unstack('secid')

    # 1. Microstructure Pressure: capture deviation from VWAP
    # Normalize by price to get percentage-based deviation
    pressure = (c - vwap) / (c + 1e-9)

    # 2. Intraday Conviction Gate: normalize by 20-day rolling volatility
    # Replacing high-low range with TS_STD of log returns to smooth out noisy microstructure
    vol_norm_pressure = pressure / (TS_STD(ret, 20) + 1e-9)

    # 3. Liquidity Exhaustion Mechanism
    # Multiply by turnover rank to filter for high-conviction liquidity events
    liquidity_gate = TS_RANK(tv, 20)
    raw_signal = vol_norm_pressure * liquidity_gate

    # 4. Temporal Smoothing
    # Increased decay window to 60 to stabilize the signal and reduce annual turnover
    smoothed = DECAYLINEAR(raw_signal, 60)

    # 5. Final Cross-Sectional Ranking
    # ZSCORE keeps the distribution stable for rank-based selection
    return ZSCORE(smoothed)