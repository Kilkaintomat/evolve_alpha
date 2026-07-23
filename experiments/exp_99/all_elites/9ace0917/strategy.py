from __future__ import annotations

import pandas as pd

from helper import RANK, DELTA, TS_MEAN, TS_STD, ZSCORE, SIGN, LOG, SCALE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Define tunable window parameters using fixed values for this run, to be optimized later
    obv_window_1 = 21  # Window for OBV slope delta calculation.
    obv_window_2 = 63  # Window for mean volume normalization related to OBV.
    px_std_window = 5  # Window for standard deviation of price changes for smooth sign.
    price_path_quality_window = 21  # Window for price path quality factor.
    mean_reversion_short_window = 5 # Short window for mean reversion price path quality
    mean_reversion_long_window = 21 # Long window for mean reversion price path quality

    # Tunable weights for combined factors
    w_mean_reversion = 1.0 # Tunable weight for the new mean reversion factor

    px = panel["adj_close"].unstack("secid")  # Adjusted close prices
    vol = panel["volume"].unstack("secid")  # Volume in shares

    # --- OBV Factor ---
    # Normalize daily price change by its standard deviation to create a smoother 'sign'
    # This replaces the hard `SIGN` function to capture more nuanced price movements.
    smooth_price_change = DELTA(px, 1) / TS_STD(px, px_std_window)

    # Calculate OBV: volume multiplied by the smooth price change, accumulated over time
    # Using fillna(0.0) for volume to handle missing data points gracefully
    obv = (smooth_price_change * vol.fillna(0.0)).cumsum()

    # Calculate the slope of OBV over a tunable window
    # Normalized by the mean volume over another tunable window to make it cross-sectionally comparable
    obv_slope = DELTA(obv, obv_window_1) / (obv_window_1 * TS_MEAN(vol, obv_window_2))

    # --- Price Path Quality Factor ---
    # Calculate the standard deviation of log-price changes over a window (volatility-adjusted price path quality)
    log_price_delta_std = TS_STD(DELTA(LOG(px), 1), price_path_quality_window)
    # Determine the sign of the price trend over the same window using smoothed log-price deltas
    # This makes the trend detection more robust and less susceptible to short-term noise.
    price_trend_sign = SIGN(TS_MEAN(DELTA(LOG(px), 1), price_path_quality_window))
    # Combine volatility-adjusted quality with trend direction
    price_path_quality_factor = log_price_delta_std * price_trend_sign

    # --- New Mean Reversion Factor ---
    # Calculate short-term price path quality
    log_price_delta_std_short = TS_STD(DELTA(LOG(px), 1), mean_reversion_short_window)
    price_trend_sign_short = SIGN(TS_MEAN(DELTA(LOG(px), 1), mean_reversion_short_window))
    price_path_quality_short = log_price_delta_std_short * price_trend_sign_short

    # Calculate long-term price path quality
    log_price_delta_std_long = TS_STD(DELTA(LOG(px), 1), mean_reversion_long_window)
    price_trend_sign_long = SIGN(TS_MEAN(DELTA(LOG(px), 1), mean_reversion_long_window))
    price_path_quality_long = log_price_delta_std_long * price_trend_sign_long

    # Normalize both short and long term path quality for comparison
    normalized_price_path_quality_short = ZSCORE(price_path_quality_short)
    normalized_price_path_quality_long = ZSCORE(price_path_quality_long)

    # Mean Reversion Factor: ratio of short-term to long-term quality factor
    # A low ratio suggests recent underperformance in quality, potentially signaling mean reversion.
    mean_reversion_factor = normalized_price_path_quality_short / normalized_price_path_quality_long

    # --- Factor Combination ---
    # Normalize factors using ZSCORE to put them on a comparable scale.
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_price_path_quality = ZSCORE(price_path_quality_factor)
    normalized_mean_reversion = ZSCORE(mean_reversion_factor)

    # Combine the factors additively with a tunable weight for the new mean reversion factor.
    # This aims to create a more robust signal by blending distinct mechanisms.
    combined_factor = normalized_obv_slope + normalized_price_path_quality + w_mean_reversion * normalized_mean_reversion

    # Rank the combined factor cross-sectionally: higher value indicates stronger expected performance
    return RANK(combined_factor)