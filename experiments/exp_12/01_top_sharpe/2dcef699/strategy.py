from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_RANK, SHIFT, SIGN, EMA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack basic data sources to wide dataframes
    vwap = panel["vwap"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    open_price = panel["open"].unstack("secid")
    close_price = panel["close"].unstack("secid")

    # Calculate a long-term volume baseline to capture volume surges safely
    long_vol_ma = TS_MEAN(volume, 120)
    # Prevent division by zero and compute the volume surge ratio
    vol_ratio = volume / long_vol_ma.where(long_vol_ma > 0)
    # Rank the surge over a 60-day window to eliminate outliers and smooth input scale
    vol_surge_rank = TS_RANK(vol_ratio, 60)

    # Measure the direction of the overnight gap (open vs previous close)
    prior_close = SHIFT(close_price, 1)
    overnight_gap = open_price - prior_close
    # Smooth the overnight gap over 21 days to capture a more stable opening regime
    smoothed_gap = TS_MEAN(overnight_gap, 21)
    gap_direction = SIGN(smoothed_gap)

    blend = None
    # Robust medium-to-long term horizons to capture persistent trends
    horizons = (60, 90, 120, 180, 250)

    for lag in horizons:
        # Compute deviation of VWAP from its rolling average
        vwap_ma = TS_MEAN(vwap, lag)
        trend_dev = vwap / vwap_ma.where(vwap_ma > 0) - 1.0

        # Condition the trend by the stable volume surge and overnight gap direction
        conditioned_signal = trend_dev * vol_surge_rank * gap_direction

        # Convert to cross-sectional rank to make horizons comparable
        sig_rank = RANK(conditioned_signal)

        # Accumulate rankings across horizons
        blend = sig_rank if blend is None else blend + sig_rank

    # Average the ranks from the various horizons
    avg_rank = blend / float(len(horizons))

    # Apply a 40-day exponential moving average to drastically reduce high trades/turnover
    smoothed_rank = EMA(avg_rank, 40)

    # Return the final cross-sectional ranking
    return RANK(smoothed_rank)