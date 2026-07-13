from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_RANK, SHIFT, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base series from the panel to wide frames
    vwap = panel["vwap"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    open_price = panel["open"].unstack("secid")
    close_price = panel["close"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")

    # Use physical turnover instead of raw volume to isolate pure liquidity surges
    # Normalize the current turnover ratio against its 120-day rolling baseline
    long_turnover_ma = TS_MEAN(turnover, 120)
    turnover_surge_raw = turnover / long_turnover_ma.where(long_turnover_ma > 0)
    # Prevent extreme single-day outliers from dominating the cross-section
    turnover_surge_stable = TS_RANK(turnover_surge_raw, 63)

    # Compute the overnight gap return (open vs previous day close)
    prev_close = SHIFT(close_price, 1)
    gap_return = open_price / prev_close.where(prev_close > 0) - 1.0
    # Convert gap to a 20-day trailing rank to prevent binary SIGN instability and smooth noise
    gap_stable = TS_RANK(gap_return, 20) - 0.5

    blend = None
    # Focus on medium-to-long term horizons to capture stable, persistent trends
    horizons = (40, 60, 90, 120, 200)

    for lag in horizons:
        # Deviation of VWAP from its rolling average
        vwap_ma = TS_MEAN(vwap, lag)
        trend_dev = vwap / vwap_ma.where(vwap_ma > 0) - 1.0

        # Condition the trend deviation by the stable physical turnover surge and the overnight gap rank
        conditioned_signal = trend_dev * turnover_surge_stable * gap_stable

        # Transform to cross-sectional rank to make horizons comparable
        sig_rank = RANK(conditioned_signal)

        # Sum across robust horizons
        blend = sig_rank if blend is None else blend + sig_rank

    # Compute the average rank across the horizons
    avg_rank = blend / float(len(horizons))

    # Smooth the final blended rankings with a 50-day DECAYLINEAR to dramatically reduce turnover
    smoothed_signal = DECAYLINEAR(avg_rank, 50)

    # Final cross-sectional ranking
    return RANK(smoothed_signal)