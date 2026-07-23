from __future__ import annotations

import pandas as pd

from helper import RANK, DELTA, TS_MEAN, TS_STD, SHIFT, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Define tunable window parameters
    obv_window = 21  # Window for OBV slope calculation. Making it tunable for optimization.
    vol_window = 63  # Window for mean volume normalization. Making it tunable for optimization.
    px_std_window = 5 # Window for standard deviation of price changes. Made tunable for optimization.
    
    # Decay windows for each factor, now independently tunable
    decay_obv_window = 21 # Decay window for OBV slope factor, now separate.
    decay_overnight_window = 5 # Decay window for overnight/intraday factor, tunable for its contribution.
    decay_vol_factor_window = 10 # Decay window for the volume factor, tunable for its contribution.

    # Weights for combining normalized factors. Tunable for optimal factor contribution.
    # Addressing the 'factor_combination_weights' insight for explicit weighting.
    w_obv_slope = 1.0 # Initial weight for OBV slope factor
    w_overnight_intraday = 1.0 # Initial weight for overnight/intraday factor
    w_vol_factor = 1.0 # Initial weight for the new volume factor

    px = panel["adj_close"].unstack("secid")             # Adjusted close prices
    vol = panel["volume"].unstack("secid")               # Volume in shares
    open_px = panel["open"].unstack("secid")    # Daily open price
    close_px = panel["close"].unstack("secid")  # Daily close price

    # --- OBV Slope Factor ---
    # Normalize daily price change by its standard deviation to create a smoother 'sign'
    # This replaces the hard `SIGN` function to capture more nuanced price movements.
    # px_std_window is now tunable for optimization.
    smooth_price_change = DELTA(px, 1) / TS_STD(px, px_std_window)

    # Calculate OBV: volume multiplied by the smooth price change, accumulated over time
    # Using fillna(0.0) for volume to handle missing data points gracefully
    obv = (smooth_price_change * vol.fillna(0.0)).cumsum()

    # Calculate the slope of OBV over a tunable window
    # Normalized by the mean volume over another tunable window to make it cross-sectionally comparable
    obv_slope_factor = DELTA(obv, obv_window) / (obv_window * TS_MEAN(vol, vol_window))

    # --- Overnight vs Intraday Return Difference Factor ---
    # This factor captures the difference between overnight return and intraday return.
    # A positive value means overnight returns were stronger than intraday returns for that day.
    overnight_return = (open_px - SHIFT(close_px, 1)) / SHIFT(close_px, 1)
    intraday_return = (close_px - open_px) / open_px
    overnight_intraday_factor = overnight_return - intraday_return

    # --- New Factor: Volume Anomaly (Turnover Ratio Change) ---
    # This factor captures the daily change in volume relative to its historical mean.
    # Addressing the 'new_mechanism_search' insight by introducing a different volume anomaly detection.
    # This aims to identify unusual volume surges or drops that are not just general volatility.
    volume_turnover_ratio = vol / TS_MEAN(vol, vol_window) # Ratio of current volume to mean volume
    volume_anomaly_factor = DELTA(volume_turnover_ratio, 1) # Daily change in this ratio

    # --- Factor Combination ---
    # Normalize each factor using ZSCORE to put them on a comparable scale,
    # ensuring no single factor dominates due to magnitude.
    normalized_obv_slope = ZSCORE(obv_slope_factor)
    normalized_overnight_intraday = ZSCORE(overnight_intraday_factor)
    normalized_volume_anomaly = ZSCORE(volume_anomaly_factor) # Normalize the new volume anomaly factor

    # Combine the normalized factors with DECAYLINEAR and explicit weights
    # Addressing the 'factor_combination_weights' and 'decay_window_tuning' insights.
    combined_factor = (
        w_obv_slope * DECAYLINEAR(normalized_obv_slope, decay_obv_window) + 
        w_overnight_intraday * DECAYLINEAR(normalized_overnight_intraday, decay_overnight_window) + 
        w_vol_factor * DECAYLINEAR(normalized_volume_anomaly, decay_vol_factor_window) 
    )

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)