from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_STD


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack relevant price and volume data
    px = panel["adj_close"].unstack("secid")  # Adjusted close prices
    vwap = panel["vwap"].unstack("secid")      # Volume-weighted average price
    high = panel["high"].unstack("secid")      # Daily high price
    low = panel["low"].unstack("secid")        # Daily low price

    # Calculate price deviation from its moving average
    # This captures the core trend component, similar to the original factor
    ma_window = 50  # Window for moving average, kept from parent for initial exploration
    gap_price = px / TS_MEAN(px, ma_window) - 1.0

    # Calculate VWAP deviation from its moving average
    # Incorporates volume-weighted price action, addressing 'missing_volume_context'
    vwap_window = 50 # Window for VWAP moving average
    gap_vwap = vwap / TS_MEAN(vwap, vwap_window) - 1.0

    # Calculate normalized daily range as a volatility component
    # This adds a measure of price action intensity, addressing 'factor_definition_simplicity'
    range_window = 20 # Window for mean range calculation
    daily_range = (high - low) / px.shift(1) # Percentage daily range
    normalized_range = daily_range / TS_MEAN(daily_range, range_window) - 1.0

    # Combine the different components into a single factor
    # Simple sum allows for interaction between price, volume, and volatility signals
    # This addresses 'single_indicator_dependence' by synthesizing multiple signals
    composite_factor = gap_price + gap_vwap + normalized_range

    # Rank the composite factor cross-sectionally
    return RANK(composite_factor)  # Higher composite value -> higher rank