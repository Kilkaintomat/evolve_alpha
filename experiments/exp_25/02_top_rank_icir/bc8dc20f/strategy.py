from __future__ import annotations
import numpy as np
import pandas as pd
from helper import ZSCORE, TS_MEAN, RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    """
    Factor: Liquidity-adjusted price momentum divergence.
    Mechanism: Combines 60-bar return momentum with price-to-VWAP divergence,
    normalized cross-sectionally to ensure stability across regimes.
    """
    # Unstack data into wide format (time x secid)
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    # Calculate 60-bar momentum: using log-returns for better distribution properties
    momentum = np.log(c / c.shift(60))
    # Calculate divergence from VWAP to measure microstructure pressure
    # A low divergence suggests the stock is trading near its volume-weighted cost
    divergence = (c - vwap) / vwap
    # Combine signals: weight momentum and reverse divergence (mean reversion of price-vwap bias)
    # Rank both to provide robust cross-sectional ordering
    signal = RANK(momentum) - RANK(divergence)
    # Return ZSCORE to ensure the factor is centered and variance-stabilized per bar
    return ZSCORE(signal)