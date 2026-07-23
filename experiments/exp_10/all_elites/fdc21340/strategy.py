from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, DECAYLINEAR, ZSCORE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")  # дневные доходности бумаг
    value = panel["value"].unstack("secid")  # дневной оборот в рублях
    vol = panel["volume"].unstack("secid")  # дневные объёмы в штуках

    # Tunable window lengths for illiquidity momentum
    ILLIQ_MOM_LONG_WINDOW = 120  # Tunable long window for illiquidity momentum, e.g., 6 months
    ILLIQ_MOM_SHORT_WINDOW = 30  # Tunable short window for illiquidity momentum, e.g., 1.5 months

    # Tunable weights for combining factors
    ILLIQ_MOM_WEIGHT = 0.5  # Weight for illiquidity momentum factor
    VOL_SURGE_WEIGHT = 0.5  # Weight for volume surge factor

    # Calculate Amihud illiquidity: |return| per ruble of volume
    # Handle division by zero by using .where(value > 0) to avoid infinite values.
    illiq_unscaled = ret.abs() / value.where(value > 0)  # |доходность| на рубль оборота (защита от нулевого оборота)

    # Scale illiquidity using ZSCORE for robustness, instead of 1/IQR
    # This addresses the 'scaling_mechanism' insight by providing a standard normalization method.
    illiq = ZSCORE(illiq_unscaled)  # Use ZSCORE for cross-sectional normalization

    # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
    # Using tunable windows for long and short terms.
    # This aims to capture trends in illiquidity rather than just its level.
    long_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_LONG_WINDOW)  # Средняя неликвидность за более долгий период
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

    # Combine illiquidity momentum and volume surge using tunable weights.
    # This addresses the 'signal_combination_weighting' insight by allowing for optimized combination.
    combined_factor = (ILLIQ_MOM_WEIGHT * illiq_mom + VOL_SURGE_WEIGHT * vol_surge)

    # Rank the combined factor cross-sectionally. Higher rank implies stronger illiquidity increase
    # and/or higher abnormal volume, which could be associated with future performance.
    # Ranking ensures cross-sectional comparability and handles different scales of components.
    return RANK(combined_factor)