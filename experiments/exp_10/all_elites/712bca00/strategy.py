from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR, DELTA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")  # дневные доходности бумаг
    value = panel["value"].unstack("secid")  # дневной оборот в рублях
    volume = panel["volume"].unstack("secid") # дневной объем в акциях
    usdrub = panel["usdrub"].unstack("secid") # курс доллар-рубль как макро-фактор

    # Tunable decay lengths for illiquidity momentum and base illiquidity calculation
    # These parameters are now exposed for optimization to improve signal responsiveness and stability.
    ILLIQ_CALC_WINDOW = 20  # Tunable window for calculating the base illiquidity momentum
    ILLIQ_MOM_LONG_DECAY = 150  # Tunable long decay window for illiquidity momentum
    ILLIQ_MOM_SHORT_DECAY = 40  # Tunable short decay window for illiquidity momentum
    ILLIQ_WEIGHT_VOLUME = 0.5 # Tunable weight for combining value-based and volume-based illiquidity
    USDRUB_TREND_WINDOW = 25 # Tunable window for calculating the USDRUB trend
    USDRUB_WEIGHT = 0.5 # Tunable weight for USDRUB trend in the combined factor

    # Calculate Amihud illiquidity components: |return| per ruble of value and |return| per share of volume
    # Handle division by zero by using .where(denominator > 0) to avoid infinite values.
    illiq_value_based = ret.abs() / value.where(value > 0)  # |доходность| на рубль оборота (защита от нулевого оборота)
    illiq_volume_based = ret.abs() / volume.where(volume > 0) # |доходность| на акцию (защита от нулевого объема)

    # Combine value-based and volume-based illiquidity using a tunable weight.
    # This expands the definition of illiquidity, integrating insights from Parent 2.
    illiq_unscaled = (illiq_value_based * (1 - ILLIQ_WEIGHT_VOLUME)) + (illiq_volume_based * ILLIQ_WEIGHT_VOLUME)

    # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
    # This makes the illiquidity metric more comparable across different periods and securities.
    iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
    # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is.
    iqr = iqr.where(iqr != 0, 1e-6)
    illiq_scaled = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization

    # Apply DECAYLINEAR to the scaled illiquidity over the `ILLIQ_CALC_WINDOW`.
    # This provides a smoothed illiquidity base for momentum calculation, making it more robust.
    illiq = DECAYLINEAR(illiq_scaled, ILLIQ_CALC_WINDOW)

    # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
    # Both long and short terms use DECAYLINEAR for consistent smoothing, using tunable decay windows.
    long_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_LONG_DECAY)  # Декайно-взвешенная средняя неликвидность за более долгий период
    short_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_SHORT_DECAY)  # Декайно-взвешенная средняя неликвидность за короткий период

    # The illiquidity momentum factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
    illiq_mom = long_term_illiq_mean - short_term_illiq_mean

    # Calculate USDRUB daily returns for macro conditioning
    usdrub_returns = DELTA(usdrub, 1) / usdrub.shift(1)
    # Calculate a decay-weighted trend for USDRUB with a tunable window
    # This integrates a macro factor, leveraging Parent 1's successful approach.
    usdrub_trend = DECAYLINEAR(usdrub_returns, USDRUB_TREND_WINDOW)

    # Combine illiquidity momentum with the USDRUB trend using a tunable weight
    # Both are Z-scored to ensure they contribute proportionally, using Parent 1's factor combination method.
    combined_factor = ZSCORE(illiq_mom) + USDRUB_WEIGHT * ZSCORE(usdrub_trend.ffill().fillna(0))

    # Rank the combined factor cross-sectionally. Higher rank implies stronger illiquidity increase
    # and/or positive USDRUB trend, which could be associated with future performance.
    return RANK(combined_factor)