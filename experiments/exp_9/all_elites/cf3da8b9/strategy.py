from __future__ import annotations

import pandas as pd

from helper import RANK, TS_CORR, SCALE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking relevant columns for cross-sectional operations
    adj_close = panel["adj_close"].unstack("secid")  # Adjusted close prices for momentum-like calculations
    vwap = panel["vwap"].unstack("secid")          # Volume-weighted average price
    volume = panel["volume"].unstack("secid")        # Trading volume in shares

    # Calculate the difference between adjusted close and VWAP
    # This captures the 'pressure' of the closing price relative to the average traded price
    price_pressure = adj_close - vwap

    # Calculate the 20-day correlation between price pressure and volume
    # A positive correlation suggests strong moves are accompanied by high volume, potentially bullish
    # A negative correlation might indicate price movements without strong volume backing, or reversal signals
    # This introduces a more complex price-volume interplay than simple price-volume correlation
    corr_price_vol = TS_CORR(price_pressure, volume, 20) # 20-day window for smoother signal

    # Scale the correlation values cross-sectionally to normalize their distribution
    # This helps in making factor values comparable across different securities and time periods
    scaled_corr = SCALE(corr_price_vol)

    # Rank the scaled correlation. Higher values indicate higher positive correlation, which might be bullish
    # The factor aims to identify and long names where strong price pressure is backed by volume
    return RANK(scaled_corr)