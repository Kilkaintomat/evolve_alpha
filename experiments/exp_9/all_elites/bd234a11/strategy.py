from __future__ import annotations

import pandas as pd

from helper import RANK, DELTA, TS_MEAN, TS_STD, SHIFT, ZSCORE, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Define tunable window parameters
    obv_window = 21  # Window for OBV slope calculation. Previously fixed at 21.
    vol_window = 63  # Window for mean volume normalization. Previously fixed at 63.
    # px_std_window made tunable to optimize the smoothing of price changes.
    px_std_window = 5
    # Decay window for the new overnight/intraday factor, tunable for its contribution.
    decay_overnight_window = 5
    # New tunable decay window for OBV slope factor, separated from obv_window for flexibility.
    decay_obv_slope_window = 10
    # New tunable window for the price standard deviation factor.
    price_std_window_for_factor = 10

    px = panel["adj_close"].unstack("secid") # Adjusted close prices
    vol = panel["volume"].unstack("secid") # Volume in shares
    open_px = panel["open"].unstack("secid") # Daily open price
    close_px = panel["close"].unstack("secid") # Daily close price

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

    # --- New Factor: Price Change Volatility (Path Quality) ---
    # This factor captures the standard deviation of daily price changes, potentially indicating
    # short-term volatility or 'choppiness' in the price path. A new mechanism for exploration.
    price_std_factor = TS_STD(DELTA(px, 1), price_std_window_for_factor)

    # --- Factor Combination ---
    # Normalize each factor using ZSCORE to put them on a comparable scale,
    # ensuring no single factor dominates due to magnitude.
    normalized_obv_slope = ZSCORE(obv_slope_factor)
    normalized_overnight_intraday = ZSCORE(overnight_intraday_factor)
    normalized_price_std = ZSCORE(price_std_factor)

    # Introduce explicit weights for factor combination to allow for differential contribution.
    w_obv_slope = 1.0 # Tunable weight for OBV slope factor
    w_overnight_intraday = 1.0 # Tunable weight for overnight/intraday factor
    w_price_std = 1.0 # Tunable weight for price standard deviation factor

    # Combine the normalized factors with DECAYLINEAR to allow for optimization of factor contributions.
    # Separate decay_obv_slope_window is now used for normalized_obv_slope.
    combined_factor = (
        w_obv_slope * DECAYLINEAR(normalized_obv_slope, decay_obv_slope_window) +
        w_overnight_intraday * DECAYLINEAR(normalized_overnight_intraday, decay_overnight_window) +
        w_price_std * DECAYLINEAR(normalized_price_std, price_std_window_for_factor)
    )

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)