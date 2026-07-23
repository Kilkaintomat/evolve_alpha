from __future__ import annotations

import pandas as pd

from helper import ZSCORE, DELTA, TS_MEAN, SIGN, DECAYLINEAR, TS_STD


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    px = panel["adj_close"].unstack("secid")  # скорректированные цены
    vol = panel["volume"].unstack("secid")  # объёмы в штуках

    # --- Tunable Parameters ---
    # Tunable window for the sign-based OBV slope calculation. This allows for optimization of responsiveness vs stability.
    obv_slope_window_length = 20  # Window for DELTA calculation for OBV slope
    # Tunable window for the smoothed price change in the composite OBV.
    decay_price_change_window = 10 # Window for DECAYLINEAR of price change
    # Tunable window for volume standard deviation in normalization.
    obv_norm_std_window = 20  # Window for TS_STD of volume
    # Tunable window for mean volume in normalization.
    obv_norm_mean_window = 20  # Window for TS_MEAN of volume

    # --- Composite OBV Calculation ---
    # First component: traditional OBV based on the sign of price change.
    obv_sign_based = (SIGN(DELTA(px, 1)) * vol.fillna(0.0)).cumsum()

    # Second component: OBV based on a smoothed price change, reflecting magnitude more directly.
    # Using DECAYLINEAR to smooth price changes, giving more weight to recent changes.
    smoothed_price_change = DECAYLINEAR(DELTA(px, 1), decay_price_change_window)
    obv_smoothed_based = (smoothed_price_change * vol.fillna(0.0)).cumsum()

    # Combine the two OBV components. A simple average for now, can be weighted in future.
    composite_obv = obv_sign_based + obv_smoothed_based

    # --- Slope Calculation and Layered Normalization ---
    # Calculate the slope of the composite OBV.
    # The slope window length is the same as the DELTA window for OBV.
    obv_slope = DELTA(composite_obv, obv_slope_window_length)

    # Layered Normalization Factor: combines standard deviation and mean of volume for robustness.
    # Using TS_STD for volatility aspect and TS_MEAN for average activity.
    vol_std = TS_STD(vol, obv_norm_std_window).fillna(0.0)
    vol_mean = TS_MEAN(vol, obv_norm_mean_window).fillna(0.0)

    # Combine std and mean, add a small epsilon to prevent division by zero, especially when volume is consistently zero.
    # This addresses the 'normalization_method' fragility.
    normalization_factor = (vol_std + vol_mean).replace(0, 1e-9)

    # Normalize the OBV slope by the layered normalization factor.
    # The slope is divided by the normalization factor to make it comparable across securities.
    normalized_slope = obv_slope / (obv_slope_window_length * normalization_factor)

    # ZSCORE the normalized slope for cross-sectional comparability.
    return ZSCORE(normalized_slope)  # Standardize the slope values