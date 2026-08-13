from __future__ import annotations
import pandas as pd
from helper import ZSCORE, RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    """
    Microstructure-liquidity alpha: Combines volume-weighted price range 
    and VWAP divergence to capture non-price-momentum anomalies.
    """
    # Unstacking core data fields
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # Calculate daily price range volatility component
    # Range normalized by close to avoid scale issues
    price_range = (high - low) / close.replace(0, 1)

    # Calculate liquidity-weighted price pressure
    # Volume divided by range represents market sensitivity
    liquidity_factor = volume / (price_range + 1e-6)

    # VWAP divergence to identify overextended price moves relative to trade flow
    vwap_divergence = (close - vwap) / close.replace(0, 1)

    # Combine signals with exponential weight decay
    # EWMA provides smoother decay than SMA, reducing turnover churn
    combined_signal = (vwap_divergence.ewm(span=20, adjust=False).mean() - 
                       liquidity_factor.ewm(span=20, adjust=False).mean())

    # Z-score normalization ensures the signal is cross-sectionally stable
    # and reduces the impact of extreme outliers in one-day volume spikes
    return ZSCORE(combined_signal)