from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")  # дневные доходности бумаг
    value = panel["value"].unstack("secid")  # дневной оборот в рублях
    vol = panel["volume"].unstack("secid")  # дневные объёмы в штуках

    # Tunable window lengths for illiquidity momentum
    ILLIQ_MOM_LONG_WINDOW = 180  # Tuned long window for illiquidity momentum, increased for more historical context
    ILLIQ_MOM_SHORT_WINDOW = 20  # Tuned short window for illiquidity momentum, reduced for higher responsiveness

    # Calculate Amihud illiquidity: |return| per ruble of volume
    # Handle division by zero by using .where(value > 0) to avoid infinite values.
    illiq_unscaled = ret.abs() / value.where(value > 0)  # |доходность| на рубль оборота (защита от нулевого оборота)

    # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
    # This makes the illiquidity metric more comparable across different periods and securities.
    # This addresses the 'scaling_factor' insight by making the scaling adaptive instead of fixed.
    iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
    # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is.
    iqr = iqr.where(iqr != 0, 1e-6)
    illiq = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization

    # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
    # Using tunable windows for long and short terms.
    # This aims to capture trends in illiquidity rather than just its level.
    long_term_illiq_mean = TS_MEAN(illiq, ILLIQ_MOM_LONG_WINDOW)  # Средняя неликвидность за более долгий период, using simple mean for stability
    # Replaced TS_MEAN with DECAYLINEAR for the short-term average to introduce smoother weighting.
    # This addresses the 'window_length_tuning' insight by making the short-term window more adaptive.
    short_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_SHORT_WINDOW)  # Декайно-взвешенная средняя неликвидность за короткий период

    # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
    # A positive value suggests illiquidity has increased over the long term relative to the short term.
    # This mechanism captures illiquidity trends, aiming for better predictive power.
    illiq_mom = long_term_illiq_mean - short_term_illiq_mean

    # --- Begin Volume Surge Component (from Parent 1) ---
    # Define window lengths for short and long term average volume. Tuned from Parent 1.
    short_window_vol = 5
    long_window_vol = 49

    # Calculate the short-term average volume using DECAYLINEAR to emphasize recent activity.
    short_avg_vol = DECAYLINEAR(vol, short_window_vol)

    # Calculate the long-term average volume using TS_MEAN as a baseline.
    long_avg_vol = TS_MEAN(vol, long_window_vol)

    # The surge is the ratio of short-term (recent, decayed) volume to long-term (baseline) volume.
    # This identifies periods where recent volume is unusually high compared to its historical average.
    vol_surge = short_avg_vol / long_avg_vol
    # --- End Volume Surge Component ---

    # Tunable weights for combining illiquidity momentum and volume surge.
    # This addresses the 'signal_combination_weighting' insight by allowing flexible contributions.
    illiq_mom_weight = 0.6  # Weight for illiquidity momentum
    vol_surge_weight = 0.4  # Weight for volume surge

    # Combine illiquidity momentum and volume surge with tunable weights.
    # This allows for optimizing the contribution of each signal.
    combined_factor = (illiq_mom_weight * illiq_mom + vol_surge_weight * vol_surge)

    # Rank the combined factor cross-sectionally. Higher rank implies stronger illiquidity increase
    # and/or higher abnormal volume, which could be associated with future performance.
    # Ranking ensures cross-sectional comparability and handles different scales of components.
    return RANK(combined_factor)