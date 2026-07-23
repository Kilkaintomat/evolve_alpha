from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR, DELTA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")  # дневные доходности бумаг
    value = panel["value"].unstack("secid")  # дневной оборот в рублях
    usdrub = panel["usdrub"].unstack("secid") # курс доллар-рубль как макро-фактор

    # Tunable window lengths for illiquidity momentum and USDRUB trend
    # These parameters are now exposed for optimization to improve signal responsiveness and stability.
    ILLIQ_MOM_LONG_WINDOW = 150  # Tunable long window for illiquidity momentum, slightly increased from parent
    ILLIQ_MOM_SHORT_WINDOW = 40  # Tunable short window for illiquidity momentum, slightly increased from parent
    USDRUB_TREND_WINDOW = 25 # Tunable window for calculating the USDRUB trend, slightly increased from parent
    USDRUB_WEIGHT = 0.5 # Tunable weight for USDRUB trend in the combined factor

    # Calculate Amihud illiquidity: |return| per ruble of volume
    # Handle division by zero by replacing zero values with a very small number to avoid infinite values and NaNs.
    # This improves coverage by ensuring a divisor is always present.
    illiq_unscaled = ret.abs() / value.replace(0, 1e-9)  # |доходность| на рубль оборота (защита от нулевого оборота)

    # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
    # This makes the illiquidity metric more comparable across different periods and securities.
    # This addresses the 'scaling_factor' insight by making the scaling adaptive instead of fixed.
    iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
    # Ensure IQR is not zero to prevent division by zero, use a small epsilon proportional to the data scale if it is.
    MIN_IQR = illiq_unscaled.abs().median() * 1e-3 # Dynamic minimum IQR to adapt to data scale
    iqr = iqr.clip(lower=MIN_IQR).where(iqr != 0, MIN_IQR) # Clip IQR with dynamic minimum and ensure it's not zero
    illiq = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization

    # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
    # Using tunable windows for long and short terms.
    # This aims to capture trends in illiquidity rather than just its level.
    # DECAYLINEAR is used for both long and short averages for consistency and smoother weighting.
    long_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_LONG_WINDOW)  # Декайно-взвешенная средняя неликвидность за более долгий период
    short_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_SHORT_WINDOW)  # Декайно-взвешенная средняя неликвидность за короткий период

    # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
    # A positive value suggests illiquidity has increased over the long term relative to the short term.
    # This mechanism captures illiquidity trends, aiming for better predictive power.
    illiq_mom = long_term_illiq_mean - short_term_illiq_mean

    # Calculate USDRUB daily returns for macro conditioning
    usdrub_returns = DELTA(usdrub, 1) / usdrub.shift(1)
    # Calculate a decay-weighted trend for USDRUB with a tunable window
    # This integrates a macro factor, addressing the 'macro_conditioning' insight.
    usdrub_trend = DECAYLINEAR(usdrub_returns, USDRUB_TREND_WINDOW)

    # Combine illiquidity momentum with the USDRUB trend using a tunable weight
    # Both are Z-scored to ensure they contribute proportionally, and the tunable weight allows
    # for optimizing the influence of the USDRUB trend.
    # Fill NaNs from the USDRUB trend with 0 instead of forward filling to prevent stale macro data propagation,
    # which helps improve coverage without implying continuation of old macro state.
    combined_factor = ZSCORE(illiq_mom) + USDRUB_WEIGHT * ZSCORE(usdrub_trend.fillna(0))

    # Rank the combined factor cross-sectionally. Higher rank implies stronger illiquidity increase
    # and/or positive USDRUB trend, which could be associated with future performance.
    return RANK(combined_factor)