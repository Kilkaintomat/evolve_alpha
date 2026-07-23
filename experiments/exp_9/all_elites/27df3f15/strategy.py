from __future__ import annotations

import pandas as pd

from helper import RANK, TS_CORR, SCALE, LOG


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking relevant columns for cross-sectional operations
    adj_close = panel["adj_close"].unstack("secid")  # Adjusted close prices for momentum-like calculations
    vwap = panel["vwap"].unstack("secid")          # Volume-weighted average price
    volume = panel["volume"].unstack("secid")        # Trading volume in shares

    # Calculate the difference between adjusted close and VWAP, relative to VWAP
    # This captures the 'pressure' of the closing price relative to the average traded price, normalized by VWAP
    # Addresses [price_pressure_definition][rigid]: makes pressure comparable across securities.
    price_pressure = (adj_close - vwap) / vwap

    # Use LOG(volume) to normalize volume distribution and reduce outlier impact
    # Addresses [alternative_volume_metric][rigid]: provides a more robust volume input.
    volume_log = LOG(volume)

    # Calculate the 20-day correlation between relative price pressure and log volume
    # A positive correlation suggests strong moves are accompanied by high volume, potentially bullish
    # This introduces a more complex price-volume interplay than simple price-volume correlation
    # Addresses [correlation_window_size][rigid]: introducing multiple windows.
    corr_price_vol_short = TS_CORR(price_pressure, volume_log, 20) # 20-day window for smoother signal

    # Calculate a longer-term correlation to capture more persistent dynamics
    # Addresses [correlation_window_size][rigid]: introducing multiple windows to reduce rigidity.
    corr_price_vol_long = TS_CORR(price_pressure, volume_log, 60) # 60-day window for longer-term signal

    # Combine short and long-term correlations to create a more robust signal
    # Averaging helps to balance responsiveness and stability, aiming to improve [low_ic].
    combined_corr = (corr_price_vol_short + corr_price_vol_long) / 2

    # Scale the combined correlation values cross-sectionally to normalize their distribution
    # This helps in making factor values comparable across different securities and time periods
    scaled_corr = SCALE(combined_corr)

    # Rank the scaled correlation. Higher values indicate higher positive correlation, which might be bullish
    # The factor aims to identify and long names where strong price pressure is backed by volume
    # The goal is to improve the very low [rank_ic] observed previously.
    return RANK(scaled_corr)