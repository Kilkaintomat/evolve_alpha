from __future__ import annotations

import pandas as pd

from helper import RANK, ZSCORE, DECAYLINEAR, DELTA, TS_SUM, LOG


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking relevant columns for cross-sectional operations
    adj_close = panel["adj_close"].unstack("secid")  # Adjusted close prices
    vwap = panel["vwap"].unstack("secid")  # Volume-weighted average price
    volume = panel["volume"].unstack("secid")  # Trading volume in shares

    # --- Price Pressure Momentum Factor ---
    # Calculate relative price pressure: (adj_close - vwap) / vwap
    # This normalizes the pressure relative to the VWAP, making it comparable across stocks.
    relative_price_pressure = (adj_close - vwap) / vwap.replace(0, 1e-9) # Avoid division by zero

    # Calculate the momentum of the relative price pressure over 20 days
    # This captures the trend in buying/selling pressure.
    price_pressure_momentum = DELTA(relative_price_pressure, 20)

    # --- Volume Ratio Factor ---
    # Log of short-term cumulative volume (20 days)
    log_vol_short = LOG(TS_SUM(volume, 20).replace(0, 1e-9)) # Avoid log of zero
    # Log of long-term cumulative volume (60 days)
    log_vol_long = LOG(TS_SUM(volume, 60).replace(0, 1e-9)) # Avoid log of zero
    # Ratio of short-term to long-term log volume to capture changes in liquidity/interest
    volume_ratio_factor = log_vol_short / log_vol_long.replace(0, 1e-9) # Avoid division by zero

    # --- Factor Combination ---
    # Normalize factors using ZSCORE to put them on a comparable scale cross-sectionally
    # This prevents one factor from dominating the combined signal due to magnitude differences.
    normalized_pp_momentum = ZSCORE(price_pressure_momentum)
    normalized_volume_ratio = ZSCORE(volume_ratio_factor)

    # Smooth normalized factors using DECAYLINEAR to give more weight to recent observations
    # Decay linear smoothing windows are chosen to be relatively slow (40 and 60 days)
    # to capture sustained trends rather than short-term noise.
    smoothed_pp_momentum = DECAYLINEAR(normalized_pp_momentum, 40)
    smoothed_volume_ratio = DECAYLINEAR(normalized_volume_ratio, 60)

    # Combine the smoothed factors. Equal weighting is a starting point, could be optimized.
    combined_factor = smoothed_pp_momentum + smoothed_volume_ratio

    # Rank the combined factor cross-sectionally to get the final signal
    # Higher rank indicates stronger positive pressure momentum and/or volume surge.
    return RANK(combined_factor)