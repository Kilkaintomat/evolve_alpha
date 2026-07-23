from __future__ import annotations

import pandas as pd

from helper import RANK, DELTA, TS_MEAN, TS_STD, CORR, ZSCORE, EMA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Define tunable window parameters for OBV factor
    obv_window = 63  # Window for OBV slope calculation, tuned for smoother signal.
    vol_window = 189  # Window for mean volume normalization, tuned for longer-term dynamics.
    px_std_window = 5  # Window for standard deviation of price changes for smooth sign.

    px = panel["adj_close"].unstack("secid")  # Adjusted close prices
    vol = panel["volume"].unstack("secid")  # Volume in shares
    ret = panel["ret"].unstack("secid")  # Daily total returns

    # --- OBV Slope Factor --- #
    # Normalize daily price change by its standard deviation to create a smoother 'sign'
    # This replaces the hard `SIGN` function to capture more nuanced price movements.
    smooth_price_change = DELTA(px, 1) / TS_STD(px, px_std_window)

    # Calculate OBV: volume multiplied by the smooth price change, accumulated over time
    # Using fillna(0.0) for volume to handle missing data points gracefully
    obv = (smooth_price_change * vol.fillna(0.0)).cumsum()

    # Calculate the slope of OBV over a tunable window
    # Normalized by the mean volume over another tunable window to make it cross-sectionally comparable
    obv_slope_factor = DELTA(obv, obv_window) / (obv_window * TS_MEAN(vol, vol_window))

    # --- Price-Volume Correlation Factor --- #
    # This new factor captures the correlation between daily returns and daily volume,
    # expecting that strong price movements accompanied by high volume are more significant.
    # Using a short correlation window to capture recent interactions.
    corr_window = 21 # Tunable window for price-volume correlation.
    # Calculate the correlation between daily returns and volume.
    price_vol_corr = CORR(ret, vol, corr_window)
    # Smooth the correlation with an EMA to reduce noise and capture more persistent trends.
    price_vol_corr_smooth = EMA(price_vol_corr, 20) # Using EMA for smoothing with an increased period of 20 days.

    # --- Factor Combination --- #
    # Normalize both factors using ZSCORE to put them on a comparable scale,
    # ensuring that their magnitudes do not disproportionately influence the combined signal.
    normalized_obv_factor = ZSCORE(obv_slope_factor)
    normalized_corr_factor = ZSCORE(price_vol_corr_smooth)

    # Combine the normalized factors with equal weighting. This simple combination
    # aims to leverage diverse signals without complex interaction assumptions.
    combined_factor = normalized_obv_factor + normalized_corr_factor

    # Rank the combined factor cross-sectionally to get the final signal.
    # This produces a continuous factor value suitable for the factor harness.
    return RANK(combined_factor)