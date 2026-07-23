from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")  # дневные доходности бумаг
    value = panel["value"].unstack("secid")  # дневной оборот в рублях
    volume = panel["volume"].unstack("secid")  # дневной объем в штуках

    # Tunable decay lengths for illiquidity momentum, adjusted for potentially sharper signal
    # Addressing the 'window_length_tuning' insight by making these values more responsive.
    ILLIQ_MOM_LONG_DECAY = 90  # Tunable long-term decay window for illiquidity momentum, shortened from 120
    ILLIQ_MOM_SHORT_DECAY = 20  # Tunable short-term decay window for illiquidity momentum, shortened from 30

    # Calculate Amihud illiquidity based on volume: |return| per share volume
    # Divide volume by 1e6 to keep illiquidity values in a reasonable range.
    # Handle division by zero by using .where(volume > 0) to avoid infinite values.
    illiq_volume_unscaled = ret.abs() / (volume.where(volume > 0) / 1e6)  # |доходность| на объем в миллионах штук

    # Calculate Amihud illiquidity based on value: |return| per ruble of volume
    # This addresses the 'operator_choice' insight by considering 'value' as an alternative base.
    illiq_value_unscaled = ret.abs() / value.where(value > 0)  # |доходность| на рубль оборота

    # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
    # This makes the illiquidity metric more comparable across different periods and securities.
    # This scaling is applied to both illiquidity measures for consistency.
    iqr_volume = illiq_volume_unscaled.quantile(0.75) - illiq_volume_unscaled.quantile(0.25)
    iqr_volume = iqr_volume.where(iqr_volume != 0, 1e-6)  # Ensure IQR is not zero
    illiq_volume = illiq_volume_unscaled * (1 / iqr_volume)

    iqr_value = illiq_value_unscaled.quantile(0.75) - illiq_value_unscaled.quantile(0.25)
    iqr_value = iqr_value.where(iqr_value != 0, 1e-6)  # Ensure IQR is not zero
    illiq_value = illiq_value_unscaled * (1 / iqr_value)

    # Combine the two illiquidity measures. This creates a more robust base illiquidity signal.
    # This leverages the 'decay_linear_application' insight by applying smoothing to a broader base.
    combined_illiq = (illiq_volume + illiq_value) / 2

    # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
    # Both long and short terms use DECAYLINEAR for consistent smoothing, preserving 'decay_linear_application'.
    long_term_illiq_mean = DECAYLINEAR(combined_illiq, ILLIQ_MOM_LONG_DECAY)  # Декайно-взвешенная средняя неликвидность за более долгий период
    short_term_illiq_mean = DECAYLINEAR(combined_illiq, ILLIQ_MOM_SHORT_DECAY)  # Декайно-взвешенная средняя неликвидность за короткий период

    # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
    # A positive value suggests illiquidity has increased over the long term relative to the short term.
    # This mechanism captures illiquidity trends, aiming for better predictive power.
    illiq_mom = long_term_illiq_mean - short_term_illiq_mean

    # Rank the illiquidity momentum cross-sectionally. Higher rank implies stronger illiquidity increase,
    # which could potentially be associated with future underperformance or illiquidity premium.
    # Ranking ensures cross-sectional comparability.
    return RANK(illiq_mom)