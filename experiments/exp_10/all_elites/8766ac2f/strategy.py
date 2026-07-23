from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR, DELTA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")  # дневные доходности бумаг
    value = panel["value"].unstack("secid")  # дневной оборот в рублях
    usdrub = panel["usdrub"].unstack("secid") # курс доллар-рубль как макро-фактор

    # Tunable window lengths for illiquidity momentum and USDRUB trend and volume surge
    # These parameters are now exposed for optimization to improve signal responsiveness and stability.
    ILLIQ_MOM_LONG_WINDOW = 160  # Tunable long window for illiquidity momentum, slightly increased from parent
    ILLIQ_MOM_SHORT_WINDOW = 45  # Tunable short window for illiquidity momentum, slightly increased from parent
    USDRUB_TREND_WINDOW = 35 # Tunable window for calculating the USDRUB trend, slightly increased to smooth.
    USDRUB_LAG = 8 # Tunable lag for USDRUB returns to capture delayed impact
    # USDRUB_WEIGHT removed, now dynamic
    VOL_SURGE_SHORT_WINDOW = 25 # Tunable short window for volume surge, to capture recent spikes, slightly increased
    VOL_SURGE_LONG_WINDOW = 70 # Tunable long window for volume surge, to establish a baseline, slightly increased
    # VOL_SURGE_WEIGHT removed, now dynamic
    USDRUB_FILLNA_VALUE = -1 # Tunable fill value for USDRUB trend NaNs (fillna_strategy_refinement)
    VOL_SURGE_FILLNA_VALUE = 0 # Tunable fill value for Volume Surge NaNs (fillna_strategy_refinement)
    DYNAMIC_WEIGHT_WINDOW = 15 # Tunable window for dynamic weighting of factor components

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
    # DECAYLINEAR is used for both long and short averages for consistency and smoother weighting.
    long_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_LONG_WINDOW)  # Декайно-взвешенная средняя неликвидность за более долгий период
    short_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_SHORT_WINDOW)  # Декайно-взвешенная средняя неликвидность за короткий период

    # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
    # A positive value suggests illiquidity has increased over the long term relative to the short term.
    # This mechanism captures illiquidity trends, aiming for better predictive power.
    illiq_mom = long_term_illiq_mean - short_term_illiq_mean

    # Calculate USDRUB daily returns for macro conditioning, using a lag
    usdrub_returns = DELTA(usdrub, USDRUB_LAG) / usdrub.shift(USDRUB_LAG)
    # Calculate a decay-weighted trend for USDRUB with a tunable window
    # This integrates a macro factor, addressing the 'macro_conditioning' insight.
    usdrub_trend = DECAYLINEAR(usdrub_returns, USDRUB_TREND_WINDOW)

    # Calculate volume surge: short-term decaying average volume over long-term decaying average volume.
    # This captures abnormal volume activity, contributing to the 'new_mechanism_exploration' insight.
    # Using DECAYLINEAR for smoothing, consistent with 'decaylinear_consistency' insight.
    short_term_volume = DECAYLINEAR(value, VOL_SURGE_SHORT_WINDOW)
    long_term_volume = DECAYLINEAR(value, VOL_SURGE_LONG_WINDOW)
    volume_surge_ratio = short_term_volume / long_term_volume.where(long_term_volume != 0, 1e-6)

    # Z-score individual components for proportional contribution
    zscored_illiq_mom = ZSCORE(illiq_mom)
    zscored_usdrub_trend = ZSCORE(usdrub_trend.fillna(method='ffill').fillna(USDRUB_FILLNA_VALUE))
    zscored_volume_surge_ratio = ZSCORE(volume_surge_ratio.fillna(method='ffill').fillna(VOL_SURGE_FILLNA_VALUE))

    # Calculate dynamic weights based on the absolute value of the Z-scored components
    # This allows components that are more consistently 'active' to have higher influence.
    usdrub_dyn_weight = DECAYLINEAR(zscored_usdrub_trend.abs(), DYNAMIC_WEIGHT_WINDOW)
    vol_surge_dyn_weight = DECAYLINEAR(zscored_volume_surge_ratio.abs(), DYNAMIC_WEIGHT_WINDOW)

    # Normalize dynamic weights to sum to 1 (or close to 1) for combination with the primary factor
    # Use a small epsilon to prevent division by zero if all weights are zero.
    total_dyn_weight = usdrub_dyn_weight + vol_surge_dyn_weight
    total_dyn_weight_normalized = total_dyn_weight.where(total_dyn_weight != 0, 1e-6)

    norm_usdrub_weight = usdrub_dyn_weight / total_dyn_weight_normalized
    norm_vol_surge_weight = vol_surge_dyn_weight / total_dyn_weight_normalized

    # Combine illiquidity momentum, USDRUB trend, and volume surge using dynamic weights
    # The primary illiquidity momentum component is added directly, and other components are weighted dynamically.
    combined_factor = zscored_illiq_mom + \
                      norm_usdrub_weight * zscored_usdrub_trend + \
                      norm_vol_surge_weight * zscored_volume_surge_ratio

    # Rank the combined factor cross-sectionally. Higher rank implies stronger illiquidity increase,
    # positive USDRUB trend, and/or higher volume surge, which could be associated with future performance.
    return RANK(combined_factor)