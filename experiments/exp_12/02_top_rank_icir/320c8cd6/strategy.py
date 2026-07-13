from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_RANK, SIGN, SHIFT, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base series from the panel
    vwap = panel["vwap"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    open_price = panel["open"].unstack("secid")
    close_price = panel["close"].unstack("secid")

    # Calculate the long-term volume baseline to normalize daily volume
    long_vol_ma = TS_MEAN(volume, 120)
    # Raw ratio captures immediate volume spikes relative to history
    vol_surge_raw = volume / long_vol_ma.where(long_vol_ma > 0)
    # Prevent extreme single-day outliers from dominating the Rank by using a trailing TS_RANK
    vol_surge_stable = TS_RANK(vol_surge_raw, 63)

    # Compute the overnight gap sign (open vs previous day close)
    prev_close = SHIFT(close_price, 1)
    gap_return = open_price / prev_close.where(prev_close > 0) - 1.0
    # The sign of this gap indicates overnight momentum / opening pricing pressure
    gap_sign = SIGN(gap_return)

    blend = None
    # Define robust low-frequency horizons to capture persistent trends
    horizons = (60, 90, 120, 180, 250)

    for lag in horizons:
        # Deviation of VWAP from its rolling average
        vwap_ma = TS_MEAN(vwap, lag)
        trend_dev = vwap / vwap_ma.where(vwap_ma > 0) - 1.0

        # Condition the trend deviation by both the stable volume surge rank and the overnight gap direction
        # This filters out low-volume trends and aligns the sign with opening overnight pressure
        conditioned_signal = trend_dev * vol_surge_stable * gap_sign

        # Transform to cross-sectional rank to make the horizons comparable and robust to scaling
        sig_rank = RANK(conditioned_signal)

        # Sum across horizons
        blend = sig_rank if blend is None else blend + sig_rank

    # Compute the average rank across the horizons
    avg_rank = blend / float(len(horizons))

    # Smooth the final blended rankings to lower execution turnover and damp short-term noise
    smoothed_signal = DECAYLINEAR(avg_rank, 10)

    # Final cross-sectional ranking
    return RANK(smoothed_signal)