from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary primitives
    close = panel['close'].unstack('secid')
    open_price = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close_prev = close.shift(1)

    # 1. Microstructure: Normalized overnight gap.
    # Captures non-efficiency in price discovery between close and next open.
    gap = (open_price / close_prev) - 1

    # 2. Path Quality: Parkinson Range Volatility (20-day mean).
    # Measures the dispersion within the day to normalize the gap signal.
    parkinson = (np.log(high / low + 1e-9)**2) / (4 * np.log(2))
    vol_norm = parkinson.rolling(20).mean()

    # 3. Volatility-Adjusted Interaction.
    # Scaling the gap by volatility distinguishes between informational gaps and high-vol noise.
    # Using ZSCORE of the ratio to bound outliers before final ranking.
    raw_signal = ZSCORE(gap / (vol_norm + 1e-9))

    # 4. Final Ranking.
    # Cross-sectional rank ensures the factor output is strictly bounded for the 
    # beta-neutral projection engine, maintaining stable long-short book sizing.
    return RANK(raw_signal)