from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR, ZSCORE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")  # дневные доходности бумаг
    value = panel["value"].unstack("secid")  # дневной оборот в рублях

    # Tunable decay lengths for illiquidity momentum and base illiquidity calculation
    # Parameterized decay windows for long-term, short-term momentum, and the base illiquidity itself
    # Allows optimization to find the best lookback periods for responsiveness and stability.
    ILLIQ_CALC_WINDOW = 20  # Tunable window for calculating the base illiquidity, e.g., 1 month
    ILLIQ_MOM_LONG_DECAY = 120  # Tunable long-term decay window for illiquidity momentum
    ILLIQ_MOM_SHORT_DECAY = 30  # Tunable short-term decay window for illiquidity momentum
    FINAL_DECAY_WINDOW = 10  # New tunable window for final smoothing of the Z-scored illiquidity momentum

    # Calculate Amihud illiquidity: |return| per ruble of value
    # Handle division by zero by using .where(value > 0) to avoid infinite values.
    illiq_unscaled = ret.abs() / value.where(value > 0)  # |доходность| на рубль оборота (защита от нулевого оборота)

    # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
    # This makes the illiquidity metric more comparable across different periods and securities.
    iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
    # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is.
    iqr = iqr.where(iqr != 0, 1e-6)
    illiq_scaled = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization

    # Apply DECAYLINEAR to the scaled illiquidity over the new `ILLIQ_CALC_WINDOW`
    # This provides a smoothed illiquidity base for momentum calculation, making it more robust.
    illiq = DECAYLINEAR(illiq_scaled, ILLIQ_CALC_WINDOW)

    # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
    # Both long and short terms use DECAYLINEAR for consistent smoothing.
    # Using tunable decay windows for both long and short terms.
    long_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_LONG_DECAY)  # Декайно-взвешенная средняя неликвидность за более долгий период
    short_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_SHORT_DECAY)  # Декайно-взвешенная средняя неликвидность за короткий период

    # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
    illiq_mom = long_term_illiq_mean - short_term_illiq_mean

    # Apply ZSCORE normalization to the illiquidity momentum term.
    illiq_mom_zscored = ZSCORE(illiq_mom)

    # Apply a final DECAYLINEAR to the Z-scored illiquidity momentum for additional smoothing.
    final_smoothed_illiq_mom = DECAYLINEAR(illiq_mom_zscored, FINAL_DECAY_WINDOW)

    # Rank the final smoothed illiquidity momentum cross-sectionally.
    return RANK(final_smoothed_illiq_mom)