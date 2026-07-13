from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_RANK, SHIFT, SIGN, EMA, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base prices and volume from the panel
    vwap = panel["vwap"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    open_price = panel["open"].unstack("secid")
    close_price = panel["close"].unstack("secid")

    # Establish a long-term volume baseline to scale the current activity
    long_vol_ma = TS_MEAN(volume, 120) 
    # Raw volume ratio measures current activity relative to its own history
    vol_ratio = volume / long_vol_ma.where(long_vol_ma > 0)
    # TS_RANK over 60 days limits the impact of extreme one-day volume spikes and stabilizes output
    vol_surge_rank = TS_RANK(vol_ratio, 60)

    # Calculate percentage-normalized overnight gap (today's open relative to yesterday's close)
    prior_close = SHIFT(close_price, 1)
    overnight_gap_pct = (open_price - prior_close) / prior_close.where(prior_close > 0)
    
    # Smooth the percentage overnight gap over a 21-day window to extract persistent opening pressure
    smoothed_gap = TS_MEAN(overnight_gap_pct, 21)
    # Compute the direction (sign) of the smoothed overnight gap
    gap_direction = SIGN(smoothed_gap)

    blend = None
    # Use slow, robust horizons to capture medium-to-long term structural trends
    horizons = (60, 90, 120, 180, 250)
    total_weight = 0.0

    for i, lag in enumerate(horizons):
        # Compute the rolling average price baseline
        vwap_ma = TS_MEAN(vwap, lag)
        # Deviation of the current vwap from its rolling average baseline
        trend_dev = vwap / vwap_ma.where(vwap_ma > 0) - 1.0

        # Condition the trend deviation on stable volume surges and overnight gap signs
        conditioned_signal = trend_dev * vol_surge_rank * gap_direction

        # Rank cross-sectionally to keep signals from different horizons scaled and comparable
        sig_rank = RANK(conditioned_signal)

        # Implement a decay-weighted blending scheme: prioritize slightly shorter horizons but keep all
        weight = float(len(horizons) - i)
        weighted_rank = sig_rank * weight
        total_weight += weight

        blend = weighted_rank if blend is None else blend + weighted_rank

    # Average the weighted ranks across all specified horizons
    avg_rank = blend / total_weight

    # Smooth the blended rankings using a 35-day EMA to further lower trade turnover
    smoothed_signal = EMA(avg_rank, 35)

    # Output final cross-sectional rank for the long-short book
    return RANK(smoothed_signal)