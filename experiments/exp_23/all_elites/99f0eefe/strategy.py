from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for intraday vs overnight decomposition
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    pc = panel['close'].unstack('secid').shift(1)
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Captured overnight gap (Open/Prev_Close) and intraday return (Close/Open)
    # This decomposes momentum into distinct microstructure legs
    gap = (o / pc) - 1
    intraday = (c / o) - 1

    # Use abnormal volume as a microstructure friction proxy to filter signals
    # Median turnover of 60 days provides a stable baseline for liquidity
    adv = v.rolling(60).median()
    abnormal_vol = v / (adv + 1e-8)

    # Create a liquidity-weighted relative strength signal
    # We combine the gaps and intraday trend, adjusted for abnormal volume pressure
    raw_signal = (intraday - gap) * RANK(abnormal_vol)

    # Scaling by trailing 21-day volatility to normalize cross-sectional risk
    vol = TS_STD(ret, 21)
    scaled_signal = ZSCORE(raw_signal) / (vol + 1e-8)

    # Apply DECAYLINEAR to improve persistence and reduce turnover compared to EMA(5)
    # This balances the signal decay horizon with the fitness regularizer
    smoothed_signal = DECAYLINEAR(scaled_signal, 20)

    # Final cross-sectional ranking to ensure the factor is relative and neutral
    return RANK(smoothed_signal)