from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR, DELTA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")  # дневные доходности бумаг
    value = panel["value"].unstack("secid")  # дневной оборот в рублях
    usdrub = panel["usdrub"].unstack("secid") # курс доллар-рубль как макро-фактор

    # Tunable window lengths for illiquidity momentum and USDRUB trend and volume surge
    # These parameters are now exposed for optimization to improve signal responsiveness and stability.
    ILLIQ_MOM_LONG_WINDOW = 150  # Tunable long window for illiquidity momentum, slightly increased from parent
    ILLIQ_MOM_SHORT_WINDOW = 40  # Tunable short window for illiquidity momentum, slightly increased from parent
    USDRUB_TREND_WINDOW = 30 # Tunable window for calculating the USDRUB trend, slightly increased to smooth. (macro_conditioning_refinement)
    USDRUB_LAG = 5 # Tunable lag for USDRUB returns to capture delayed impact (macro_factor_weight_tuning)
    USDRUB_WEIGHT = 0.5 # Tunable weight for USDRUB trend in the combined factor, now flexible. (macro_factor_weight_tuning)
    USDRUB_TREND_SMOOTHING_WINDOW = 10 # New tunable window for additional smoothing of USDRUB returns
    VOL_SURGE_SHORT_WINDOW = 20 # Tunable short window for volume surge, to capture recent spikes
    VOL_SURGE_LONG_WINDOW = 60 # Tunable long window for volume surge, to establish a baseline
    VOL_SURGE_WEIGHT = 0.2 # Tunable weight for volume surge in the combined factor, now flexible. (volume_surge_weight_tuning)

    # Calculate Amihud illiquidity: |return| per ruble of volume
    # Handle division by zero by using .where(value > 0) to avoid infinite values.
    illiq_unscaled = ret.abs() / value.where(value > 0)  # |доходность| на рубль оборота (защита от нулевого оборота)

    # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
    # This makes the illiquidity metric more comparable across different periods and securities.
    # This addresses the 'scaling_factor' insight by making the scaling adaptive instead of fixed.
    iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
    # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is.
    iqr = iqr.where(iqr != 0, 1e-6)
    illiq_scaled_iqr = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization
    illiq_zscored = ZSCORE(illiq_unscaled) # Z-score normalized illiquidity for robustness.
    illiq = (illiq_scaled_iqr + illiq_zscored) / 2 # Combine IQR scaled and Z-scored illiquidity.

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

    # Calculate USDRUB daily returns for macro conditioning, using a lag
    usdrub_returns = DELTA(usdrub, USDRUB_LAG) / usdrub.shift(USDRUB_LAG)
    # Smooth USDRUB returns further with DECAYLINEAR for better trend capture
    usdrub_returns_smoothed = DECAYLINEAR(usdrub_returns, USDRUB_TREND_SMOOTHING_WINDOW)
    # Calculate a decay-weighted trend for USDRUB with a tunable window
    # This integrates a macro factor, addressing the 'macro_conditioning' insight.
    usdrub_trend = DECAYLINEAR(usdrub_returns_smoothed, USDRUB_TREND_WINDOW)

    # Calculate volume surge: short-term decaying average volume over long-term decaying average volume.
    # This captures abnormal volume activity, contributing to the 'new_mechanism_exploration' insight.
    # Using DECAYLINEAR for smoothing, consistent with 'decaylinear_consistency' insight.
    short_term_volume = DECAYLINEAR(value, VOL_SURGE_SHORT_WINDOW)
    long_term_volume = DECAYLINEAR(value, VOL_SURGE_LONG_WINDOW)
    volume_surge_unscaled = short_term_volume / long_term_volume.where(long_term_volume != 0, 1e-6)

    # Dynamically scale volume surge by the inverse of its interquartile range (IQR)
    # This makes the volume surge metric more comparable across different periods and securities.
    iqr_vol = volume_surge_unscaled.quantile(0.75) - volume_surge_unscaled.quantile(0.25)
    # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is.
    iqr_vol = iqr_vol.where(iqr_vol != 0, 1e-6)
    volume_surge_scaled_iqr = volume_surge_unscaled * (1 / iqr_vol) # Scale volume surge by 1/IQR for normalization
    volume_surge_zscored = ZSCORE(volume_surge_unscaled) # Z-score normalized volume surge.
    volume_surge_scaled = (volume_surge_scaled_iqr + volume_surge_zscored) / 2 # Combine IQR scaled and Z-scored volume surge.


    # Combine illiquidity momentum, USDRUB trend, and volume surge using tunable weights
    # All components are Z-scored to ensure they contribute proportionally, addressing 'factor_combination_method'.
    # ffill().fillna(0) is used as a robust way to handle NaNs, addressing 'fill_na_strategy'.
    combined_factor = ZSCORE(illiq_mom) + \
                      USDRUB_WEIGHT * ZSCORE(usdrub_trend.ffill().fillna(0)) + \
                      VOL_SURGE_WEIGHT * ZSCORE(volume_surge_scaled.ffill().fillna(0))

    # Rank the combined factor cross-sectionally. Higher rank implies stronger illiquidity increase,
    # positive USDRUB trend, and/or higher volume surge, which could be associated with future performance.
    return RANK(combined_factor)