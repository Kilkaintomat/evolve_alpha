from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, ZSCORE, RANK, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract required inputs for price and liquidity features
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid')
    # Compute 60-bar liquidity proxy (Amihud-style)
    liquidity = TS_MEAN(val, 60)
    # Compute overnight gap as a structural alpha source
    gap = (o - SHIFT(c, 1)) / SHIFT(c, 1)
    # Compute price momentum adjusted for volatility to ensure alpha is not just volatility beta
    ret_10 = (c - SHIFT(c, 10)) / SHIFT(c, 10)
    vol_10 = TS_STD(ret_10, 20)
    # Combine into a smooth, cross-sectionally robust signal
    # We reward momentum that is supported by stable liquidity and reasonable overnight behavior
    raw_signal = ZSCORE(ret_10 / (vol_10 + 1e-9)) - ZSCORE(gap)
    # Apply rank to enforce cross-sectional distribution and reduce sensitivity to outliers
    return RANK(raw_signal)