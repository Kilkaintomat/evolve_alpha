from __future__ import annotations

import pandas as pd

from helper import RANK, DELTA, TS_MEAN, TS_STD, ZSCORE, CORR # Added CORR for price-volume correlation

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Define tunable window parameters
    obv_window = 20  # Window for OBV slope calculation, adjusted for more responsiveness
    vol_window = 60  # Window for mean volume normalization, adjusted
    px_std_window = 7 # Window for standard deviation of price changes for smooth sign (used in parent, kept for context)
    corr_window = 10 # New window for price-volume correlation factor

    px = panel["adj_close"].unstack("secid")             # Adjusted close prices
    vol = panel["volume"].unstack("secid")               # Volume in shares
    vwap = panel["vwap"].unstack("secid")                 # Volume-weighted average price
    open_px = panel["open"].unstack("secid")             # Open price
    high_px = panel["high"].unstack("secid")             # High price
    low_px = panel["low"].unstack("secid")               # Low price

    # --- OBV Factor --- 
    # Calculate a more nuanced price direction using VWAP and average of OHLC prices
    # This replaces the previous 'smooth_price_change' which proved less effective.
    # (close + open + high + low) / 4 provides a daily average price point.
    # The difference from VWAP captures intra-day price pressure relative to typical trading activity.
    price_direction = ((px + open_px + high_px + low_px) / 4 - vwap)

    # Calculate OBV: volume multiplied by the new price direction, accumulated over time
    # Using fillna(0.0) for volume to handle missing data points gracefully
    obv = (price_direction * vol.fillna(0.0)).cumsum()

    # Calculate the slope of OBV over a tunable window
    # Normalized by the mean volume over another tunable window to make it cross-sectionally comparable
    obv_slope = DELTA(obv, obv_window) / (obv_window * TS_MEAN(vol, vol_window))

    # --- Price-Volume Correlation Factor ---
    # This new factor captures the relationship between daily price changes and daily volume.
    # A positive correlation suggests price moves are confirmed by volume, indicating conviction.
    price_change = DELTA(px, 1)
    price_vol_corr = CORR(price_change, vol, corr_window)

    # --- Factor Combination ---
    # Normalize factors using ZSCORE to put them on a comparable scale.
    # This ensures both factors contribute meaningfully without one dominating due to magnitude.
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_price_vol_corr = ZSCORE(price_vol_corr)

    # Combine the normalized factors by simple summation.
    # This creates a composite signal leveraging both OBV trend and price-volume relationship.
    combined_factor = normalized_obv_slope + normalized_price_vol_corr

    # Rank the combined factor cross-sectionally: higher value indicates stronger expected performance
    return RANK(combined_factor)