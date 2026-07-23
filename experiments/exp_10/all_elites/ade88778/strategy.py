from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")  # дневные доходности бумаг
    value = panel["value"].unstack("secid")  # дневной оборот в рублях

    # Tunable window lengths for illiquidity momentum
    ILLIQ_MOM_LONG_WINDOW = 120  # Tunable long window for illiquidity momentum, e.g., 6 months
    ILLIQ_MOM_SHORT_WINDOW = 30  # Tunable short window for illiquidity momentum, e.g., 1.5 months
    MIN_IQR = 1e-5  # Minimum Interquartile Range to prevent division by zero or extreme scaling

    # Calculate Amihud illiquidity: |return| per ruble of volume
    # Handle division by zero by using .where(value > 0) to avoid infinite values.
    illiq_unscaled = ret.abs() / value.where(value > 0)  # |доходность| на рубль оборота (защита от нулевого оборота)

    # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
    # This makes the illiquidity metric more comparable across different periods and securities.
    # This addresses the 'scaling_factor_robustness' and 'epsilon_for_iqr' insights by making the scaling adaptive and more stable.
    iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
    # Ensure IQR is not zero or extremely small to prevent division by zero or excessive scaling.
    iqr = iqr.clip(lower=MIN_IQR)
    illiq = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization

    # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
    # Using tunable windows for long and short terms, and DECAYLINEAR for both to ensure consistent smoothing.
    # This addresses the 'window_length_tuning' and 'decay_linear_application' insights.
    long_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_LONG_WINDOW)  # Декайно-взвешенная средняя неликвидность за более долгий период
    short_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_SHORT_WINDOW)  # Декайно-взвешенная средняя неликвидность за короткий период

    # The illiquidity momentum factor is the difference.
    # A positive value suggests illiquidity has increased over the long term relative to the short term.
    illiq_mom_factor = long_term_illiq_mean - short_term_illiq_mean

    # --- New: Volume Surge Component ---
    # Tunable window lengths for volume surge
    VOLUME_SURGE_SHORT_WINDOW = 20  # Short window for volume surge, e.g., 1 month
    VOLUME_SURGE_LONG_WINDOW = 60  # Long window for volume surge, e.g., 3 months

    # Calculate short and long term decaying averages of trade value
    short_term_value_mean = DECAYLINEAR(value, VOLUME_SURGE_SHORT_WINDOW)
    long_term_value_mean = DECAYLINEAR(value, VOLUME_SURGE_LONG_WINDOW)

    # Volume surge factor: ratio of short-term to long-term average value.
    # A value > 1 suggests a recent surge in trading activity.
    # Handle division by zero for long_term_value_mean
    volume_surge_factor = (short_term_value_mean / long_term_value_mean.where(long_term_value_mean > 0)).fillna(1.0) # Fill NaN with 1.0 to neutralize if no long-term value

    # --- Combine Factors ---
    # Aggregating the illiquidity momentum and volume surge factors.
    # This aims to diversify the signal and improve overall robustness as suggested by 'feature_interaction'.
    combined_factor = illiq_mom_factor + volume_surge_factor

    # Rank the combined factor cross-sectionally. Higher rank implies a stronger signal for the combined mechanism.
    return RANK(combined_factor)