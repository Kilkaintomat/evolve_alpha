from __future__ import annotations

import pandas as pd

from helper import RANK, DELTA, TS_MEAN, TS_STD, SHIFT, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Define tunable window parameters
    # obv_window made tunable to optimize the sensitivity of OBV slope calculation.
    obv_window = 28  # Tunable window for OBV slope calculation (default 28, range 10-60)
    vol_window = 63  # Window for mean volume normalization. Previously fixed at 63.
    # px_std_window made tunable to optimize the smoothing of price changes.
    px_std_window = 5
    # Decay window for the new overnight/intraday factor, tunable for its contribution.
    decay_overnight_window = 5
    # Decay window for the newly introduced volume standard deviation factor
    decay_vol_std_window = 10

    # Weights for combining normalized factors. Tunable for optimal factor contribution.
    # Addressing the 'factor_combination_weights' insight for explicit and tunable weighting.
    w_obv_slope = 1.0 # Initial weight for OBV slope factor (default 1.0, range 0.1-2.0)
    w_overnight_intraday = 1.0 # Initial weight for overnight/intraday factor (default 1.0, range 0.1-2.0)
    w_vol_std = 1.0 # Initial weight for the new volume standard deviation factor (default 1.0, range 0.1-2.0)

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

    # Calculate the slope of OBV over a tunable 'obv_window'
    # Normalized by the mean volume over another tunable window to make it cross-sectionally comparable
    obv_slope_factor = DELTA(obv, obv_window) / (obv_window * TS_MEAN(vol, vol_window))

    # --- New Factor: Overnight vs Intraday Return Difference ---
    # This factor captures the difference between overnight return and intraday return.
    # A positive value means overnight returns were stronger than intraday returns for that day.
    overnight_return = (open_px - SHIFT(close_px, 1)) / SHIFT(close_px, 1)
    intraday_return = (close_px - open_px) / open_px
    overnight_intraday_factor = overnight_return - intraday_return

    # --- New Factor: Volume Volatility ---
    # This factor captures the standard deviation of volume over a period, to signal unusual volume activity.
    # Addressing the 'new_mechanism_search' insight by introducing a vol-of-vol related factor.
    volume_std_factor = TS_STD(vol, vol_window) # Reusing vol_window, but could be made separate tunable

    # --- Factor Combination ---
    # Normalize each factor using ZSCORE to put them on a comparable scale,
    # ensuring no single factor dominates due to magnitude.
    normalized_obv_slope = ZSCORE(obv_slope_factor)
    normalized_overnight_intraday = ZSCORE(overnight_intraday_factor)
    normalized_volume_std = ZSCORE(volume_std_factor) # Normalize the new volume volatility factor

    # Combine the normalized factors with DECAYLINEAR and explicit, tunable weights
    # Addressing the 'factor_combination_weights' insight.
    combined_factor = (
        w_obv_slope * DECAYLINEAR(normalized_obv_slope, obv_window) + # obv_window is now tunable
        w_overnight_intraday * DECAYLINEAR(normalized_overnight_intraday, decay_overnight_window) +
        w_vol_std * DECAYLINEAR(normalized_volume_std, decay_vol_std_window) # Integrate the new volume volatility factor with its own tunable weight and decay
    )

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)