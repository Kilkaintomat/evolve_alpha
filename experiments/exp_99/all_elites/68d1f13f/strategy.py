from __future__ import annotations

import pandas as pd

from helper import RANK, DELTA, TS_MEAN, TS_STD, SHIFT, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Define tunable window parameters
    # obv_window made tunable for the OBV slope calculation.
    obv_window = 21
    # vol_window made tunable for mean volume normalization and volume volatility.
    vol_window = 63
    # px_std_window made tunable to optimize the smoothing of price changes.
    px_std_window = 5
    # Decay window for the new overnight/intraday factor, tunable for its contribution.
    decay_overnight_window = 5
    # Decay window for the newly introduced volume standard deviation factor
    decay_vol_std_window = 10
    # Window for the new abnormal volume factor, to be tuned.
    abnormal_vol_window = 20
    # New decay window for abnormal volume factor, separated from its calculation window for finer control.
    decay_abnormal_vol_window = 5

    # Weights for combining normalized factors. Tunable for optimal factor contribution.
    # Addressing the 'factor_combination_weights' insight for explicit weighting.
    w_obv_slope = 1.0  # Initial weight for OBV slope factor
    w_overnight_intraday = 1.0  # Initial weight for overnight/intraday factor
    w_vol_std = 1.0  # Initial weight for the new volume standard deviation factor
    w_abnormal_vol = 1.5 # Initial weight for the new abnormal volume factor, increased to give it more prominence after refinement

    px = panel["adj_close"].unstack("secid")  # Adjusted close prices
    vol = panel["volume"].unstack("secid")  # Volume in shares
    open_px = panel["open"].unstack("secid")  # Daily open price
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

    # --- New Factor: Overnight vs Intraday Return Difference ---
    # This factor captures the difference between overnight return and intraday return.
    # A positive value means overnight returns were stronger than intraday returns for that day.
    overnight_return = (open_px - SHIFT(close_px, 1)) / SHIFT(close_px, 1)
    intraday_return = (close_px - open_px) / open_px
    overnight_intraday_factor = overnight_return - intraday_return

    # --- New Factor: Volume Volatility ---
    # This factor captures the standard deviation of volume over a period, to signal unusual volume activity.
    # Addressing the 'new_mechanism_search' insight by introducing a vol-of-vol related factor.
    volume_std_factor = TS_STD(vol, vol_window)  # Reusing vol_window, but could be made separate tunable

    # --- New Factor: Abnormal Volume ---
    # This factor identifies periods where current volume significantly deviates from its historical average.
    # Refined the calculation to incorporate volume standard deviation for a more robust signal.
    # Addresses the 'new_mechanism_search' insight for more sophisticated abnormal volume detection.
    abnormal_volume_factor = (vol / (TS_MEAN(vol, abnormal_vol_window) + TS_STD(vol, abnormal_vol_window))) - 1

    # --- Factor Combination ---
    # Normalize each factor using ZSCORE to put them on a comparable scale,
    # ensuring no single factor dominates due to magnitude.
    normalized_obv_slope = ZSCORE(obv_slope_factor)
    normalized_overnight_intraday = ZSCORE(overnight_intraday_factor)
    normalized_volume_std = ZSCORE(volume_std_factor)  # Normalize the new volume volatility factor
    normalized_abnormal_vol = ZSCORE(abnormal_volume_factor) # Normalize the new abnormal volume factor

    # Combine the normalized factors with DECAYLINEAR and explicit weights
    # Addressing the 'factor_combination_weights' insight.
    combined_factor = (
        w_obv_slope * DECAYLINEAR(normalized_obv_slope, obv_window) +
        w_overnight_intraday * DECAYLINEAR(normalized_overnight_intraday, decay_overnight_window) +
        w_vol_std * DECAYLINEAR(normalized_volume_std, decay_vol_std_window) +
        w_abnormal_vol * DECAYLINEAR(normalized_abnormal_vol, decay_abnormal_vol_window) # Integrate new factor with its own weight and separated decay window
    )

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)