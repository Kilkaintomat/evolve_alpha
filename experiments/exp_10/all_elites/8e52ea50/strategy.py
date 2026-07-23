from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR, DELTA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")  # дневные доходности бумаг
    value = panel["value"].unstack("secid")  # дневной оборот в рублях
    vol = panel["volume"].unstack("secid")  # дневные объёмы в штуках
    usdrub = panel["usdrub"].unstack("secid") # курс доллар-рубль как макро-фактор

    # Tunable window lengths for illiquidity momentum, USDRUB trend, and volume surge
    # These parameters are now exposed for optimization to improve signal responsiveness and stability.
    ILLIQ_MOM_LONG_WINDOW = 150  # Tunable long window for illiquidity momentum
    ILLIQ_MOM_SHORT_WINDOW = 40  # Tunable short window for illiquidity momentum
    USDRUB_TREND_WINDOW = 30 # Tunable window for calculating the USDRUB trend
    USDRUB_LAG = 5 # Tunable lag for USDRUB returns to capture delayed impact
    USDRUB_WEIGHT = 0.5 # Tunable weight for USDRUB trend in the combined factor
    VOL_SURGE_SHORT_WINDOW = 20 # Tunable short window for volume surge, to capture recent spikes
    VOL_SURGE_LONG_WINDOW = 60 # Tunable long window for volume surge, to establish a baseline
    VOL_SURGE_WEIGHT = 0.2 # Tunable weight for volume surge in the combined factor

    # Tunable weights for combining illiquidity momentum and volume surge
    # This addresses the 'signal_combination_weighting' insight by allowing flexible calibration.
    ILLIQ_MOM_COMB_WEIGHT = 0.6  # Tunable weight for illiquidity momentum in the final factor
    VOL_SURGE_COMB_WEIGHT = 0.4  # Tunable weight for volume surge in the final factor

    # Calculate Amihud illiquidity: |return| per ruble of volume
    # Handle division by zero by using .where(value > 0) to avoid infinite values.
    illiq_unscaled = ret.abs() / value.where(value > 0)  # |доходность| на рубль оборота (защита от нулевого оборота)

    # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
    # This makes the illiquidity metric more comparable across different periods and securities.
    # This addresses the 'adaptive_scaling_success' insight by making the scaling adaptive instead of fixed.
    iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
    # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is.
    iqr = iqr.where(iqr != 0, 1e-6)
    illiq = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization

    # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
    # Using tunable windows for long and short terms.
    # This aims to capture trends in illiquidity rather than just its level.
    # DECAYLINEAR is used for both long and short averages for consistency and smoother weighting.
    # This preserves the 'decaylinear_consistency' insight.
    long_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_LONG_WINDOW)  # Декайно-взвешенная средняя неликвидность за более долгий период
    short_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_SHORT_WINDOW)  # Декайно-взвешенная средняя неликвидность за короткий период

    # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
    # A positive value suggests illiquidity has increased over the long term relative to the short term.
    illiq_mom = long_term_illiq_mean - short_term_illiq_mean

    # Calculate USDRUB daily returns for macro conditioning, using a lag
    usdrub_returns = DELTA(usdrub, USDRUB_LAG) / usdrub.shift(USDRUB_LAG)
    # Calculate a decay-weighted trend for USDRUB with a tunable window
    usdrub_trend = DECAYLINEAR(usdrub_returns, USDRUB_TREND_WINDOW)

    # Calculate volume surge: short-term decaying average volume over long-term decaying average volume.
    # This captures abnormal volume activity.
    # Using DECAYLINEAR for smoothing, consistent with 'decaylinear_consistency' insight.
    short_term_volume = DECAYLINEAR(vol, VOL_SURGE_SHORT_WINDOW)
    long_term_volume = DECAYLINEAR(vol, VOL_SURGE_LONG_WINDOW)
    volume_surge_ratio = short_term_volume / long_term_volume.where(long_term_volume != 0, 1e-6)

    # Combine illiquidity momentum and volume surge using tunable weights after Z-scoring
    # All components are Z-scored to ensure they contribute proportionally.
    # ffill().fillna(0) is used as a robust way to handle NaNs.
    # This addresses the 'signal_combination_weighting' insight.
    combined_factor = (ILLIQ_MOM_COMB_WEIGHT * ZSCORE(illiq_mom.ffill().fillna(0))) + \
                      (VOL_SURGE_COMB_WEIGHT * ZSCORE(volume_surge_ratio.ffill().fillna(0))) + \
                      (USDRUB_WEIGHT * ZSCORE(usdrub_trend.ffill().fillna(0)))

    # Rank the combined factor cross-sectionally. Higher rank implies stronger illiquidity increase,
    # positive USDRUB trend, and/or higher volume surge, which could be associated with future performance.
    return RANK(combined_factor)