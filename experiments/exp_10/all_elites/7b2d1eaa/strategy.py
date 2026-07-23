from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR, ZSCORE, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")  # дневные доходности бумаг
    value = panel["value"].unstack("secid")  # дневной оборот в рублях
    volume = panel["volume"].unstack("secid") # дневной объем в акциях
    usdrub = panel["usdrub"].unstack("secid") # курс доллар-рубль как макро-фактор
    close = panel["close"].unstack("secid") # цена закрытия
    vwap = panel["vwap"].unstack("secid") # VWAP цена

    # Tunable window lengths for illiquidity momentum and USDRUB trend and volume surge
    ILLIQ_MOM_LONG_WINDOW = 120  # Tunable long window for illiquidity momentum. Adjusted to a more common value.
    ILLIQ_MOM_SHORT_WINDOW = 30  # Tunable short window for illiquidity momentum. Adjusted to a more common value.
    USDRUB_TREND_WINDOW = 30 # Tunable window for calculating the USDRUB trend. (macro_conditioning_refinement)
    USDRUB_LAG = 5 # Tunable lag for USDRUB returns to capture delayed impact (macro_factor_weight_tuning)
    USDRUB_WEIGHT = 0.5 # Tunable weight for USDRUB trend in the combined factor
    VOL_SURGE_SHORT_WINDOW = 20 # Tunable short window for volume surge
    VOL_SURGE_LONG_WINDOW = 60 # Tunable long window for volume surge
    VOL_SURGE_WEIGHT = 0.2 # Tunable weight for volume surge in the combined factor
    CLOSE_VWAP_WINDOW = 5 # Tunable window for the new close vs VWAP factor
    MIN_IQR = 1e-5  # Minimum Interquartile Range to prevent division by zero or extreme scaling. Addresses 'min_iqr_threshold_tuning'.
    ILLIQ_WEIGHT_VOLUME = 0.5 # Tunable parameter for weighting value-based vs. volume-based illiquidity. Addresses 'weight_parameter_tuning'.

    # Calculate Amihud illiquidity components: |return| per ruble of value and |return| per share of volume.
    # Handle division by zero by using .where(denominator > 0) to avoid infinite values.
    illiq_value_based = ret.abs() / value.where(value > 0)  # |доходность| на рубль оборота (защита от нулевого оборота)
    illiq_volume_based = ret.abs() / volume.where(volume > 0) # |доходность| на акцию (защита от нулевого объема)

    # Combine value-based and volume-based illiquidity using a tunable weight.
    # This expands the definition of illiquidity, addressing the 'alternative_illiquidity_metric' insight.
    illiq_unscaled = (illiq_value_based * (1 - ILLIQ_WEIGHT_VOLUME)) + (illiq_volume_based * ILLIQ_WEIGHT_VOLUME)

    # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
    # This makes the illiquidity metric more comparable across different periods and securities.
    iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
    # Ensure IQR is not zero or extremely small to prevent division by zero or excessive scaling.
    iqr = iqr.clip(lower=MIN_IQR)
    illiq = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization

    # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
    # Using tunable windows for long and short terms.
    # DECAYLINEAR is used for both long and short averages for consistency and smoother weighting.
    long_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_LONG_WINDOW)  # Декайно-взвешенная средняя неликвидность за более долгий период
    short_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_SHORT_WINDOW)  # Декайно-взвешенная средняя неликвидность за короткий период

    # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
    # A positive value suggests illiquidity has increased over the long term relative to the short term.
    illiq_mom = long_term_illiq_mean - short_term_illiq_mean

    # Calculate USDRUB daily returns for macro conditioning, using a lag
    usdrub_returns = DELTA(usdrub, USDRUB_LAG) / usdrub.shift(USDRUB_LAG)
    # Calculate a decay-weighted trend for USDRUB with a tunable window
    # This integrates a macro factor.
    usdrub_trend = DECAYLINEAR(usdrub_returns, USDRUB_TREND_WINDOW)

    # Calculate volume surge: short-term decaying average volume over long-term decaying average volume.
    # This captures abnormal volume activity.
    short_term_volume = DECAYLINEAR(value, VOL_SURGE_SHORT_WINDOW)
    long_term_volume = DECAYLINEAR(value, VOL_SURGE_LONG_WINDOW)
    volume_surge_ratio = short_term_volume / long_term_volume.where(long_term_volume != 0, 1e-6)

    # New factor: spread between close and VWAP, smoothed to capture consistent pressure.
    close_to_vwap = DECAYLINEAR(close - vwap, CLOSE_VWAP_WINDOW)

    # Combine illiquidity momentum, USDRUB trend, volume surge, and close-to-vwap using tunable weights
    # All components are Z-scored to ensure they contribute proportionally.
    # ffill().fillna(0) is used as a robust way to handle NaNs.
    combined_factor = ZSCORE(illiq_mom) + \
                      USDRUB_WEIGHT * ZSCORE(usdrub_trend.ffill().fillna(0)) + \
                      VOL_SURGE_WEIGHT * ZSCORE(volume_surge_ratio.ffill().fillna(0)) + \
                      0.1 * ZSCORE(close_to_vwap.ffill().fillna(0))

    # Rank the combined factor cross-sectionally. Higher rank implies stronger illiquidity increase,
    # positive USDRUB trend, and/or higher volume surge, which could be associated with future performance.
    return RANK(combined_factor)