from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_RANK, SHIFT, SIGN, EMA, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base prices and volume from the panel
    vwap = panel["vwap"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    open_price = panel["open"].unstack("secid")
    close_price = panel["close"].unstack("secid")

    # Establish multi-window volume baselines to make the surge conditioning robust
    vol_ma_long = TS_MEAN(volume, 120)
    vol_ma_short = TS_MEAN(volume, 30)
    # Blend the volume baselines to prevent rigid reliance on a single window
    blended_vol_ma = 0.7 * vol_ma_long + 0.3 * vol_ma_short

    # Raw volume ratio measures current activity relative to the blended baseline
    vol_ratio = volume / blended_vol_ma.where(blended_vol_ma > 0)
    # TS_RANK over 60 days limits the impact of extreme one-day volume spikes and stabilizes output
    vol_surge_rank = TS_RANK(vol_ratio, 60)

    # Calculate percentage-normalized overnight gap (today's open relative to yesterday's close)
    prior_close = SHIFT(close_price, 1)
    overnight_gap_pct = (open_price - prior_close) / prior_close.where(prior_close > 0)
    
    # Smooth the percentage overnight gap over a 21-day window to extract persistent opening pressure
    # We preserve the continuous magnitude scale of the gap rather than applying a binary SIGN operator
    smoothed_gap = TS_MEAN(overnight_gap_pct, 21)

    blend = None
    # Use slow, robust horizons to capture medium-to-long term structural trends
    horizons = (60, 90, 120, 180, 250)
    total_weight = 0.0

    for i, lag in enumerate(horizons):
        # Compute the rolling average price baseline
        vwap_ma = TS_MEAN(vwap, lag)
        # Deviation of the current vwap from its rolling average baseline
        trend_dev = vwap / vwap_ma.where(vwap_ma > 0) - 1.0

        # Condition the trend deviation on stable volume surges and continuous overnight gap magnitude
        conditioned_signal = trend_dev * vol_surge_rank * smoothed_gap

        # Rank cross-sectionally to keep signals from different horizons scaled and comparable
        sig_rank = RANK(conditioned_signal)

        # Implement a decay-weighted blending scheme: prioritize slightly shorter horizons but keep all
        weight = float(len(horizons) - i)
        weighted_rank = sig_rank * weight
        total_weight += weight

        blend = weighted_rank if blend is None else blend + weighted_rank

    # Average the weighted ranks across all specified horizons
    avg_rank = blend / total_weight

    # Smooth the blended rankings using a 60-day EMA to drastically lower trade turnover
    smoothed_signal = EMA(avg_rank, 60)

    # Output final cross-sectional rank for the long-short book
    return RANK(smoothed_signal)