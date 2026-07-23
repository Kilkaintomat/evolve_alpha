from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR, DELTA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")  # дневные доходности бумаг
    value = panel["value"].unstack("secid")  # дневной оборот в рублях
    vol = panel["volume"].unstack("secid") # дневные объёмы в штуках
    usdrub = panel["usdrub"].unstack("secid") # курс доллар-рубль как макро-фактор
    adj_close = panel["adj_close"].unstack("secid") # скорректированная цена для расчета волатильности

    # Tunable window lengths for illiquidity momentum and USDRUB trend and volume surge
    # These parameters are now exposed for optimization to improve signal responsiveness and stability.
    # Reverting to previously strong performing window lengths for illiquidity momentum, based on lineage.
    ILLIQ_MOM_LONG_WINDOW = 120  # Tunable long window for illiquidity momentum, previously shown effective
    ILLIQ_MOM_SHORT_WINDOW = 30  # Tunable short window for illiquidity momentum, previously shown effective
    USDRUB_TREND_WINDOW = 30 # Tunable window for calculating the USDRUB trend, slightly increased to smooth. (macro_conditioning_refinement)
    USDRUB_LAG = 5 # Tunable lag for USDRUB returns to capture delayed impact (macro_factor_weight_tuning)
    VOL_SURGE_SHORT_WINDOW = 20 # Tunable short window for volume surge, to capture recent spikes
    VOL_SURGE_LONG_WINDOW = 60 # Tunable long window for volume surge, to establish a baseline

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

    # Introduce an alternative illiquidity measure: price volatility scaled by volume
    # This diversifies the illiquidity signal, exploring 'amiud_illiquidity_definition' alternative.
    price_volatility = adj_close.pct_change().abs()
    price_based_illiq = price_volatility / vol.where(vol > 0)
    # Scale price-based illiquidity adaptively by 1/IQR, similar to Amihud illiquidity.
    iqr_pb = price_based_illiq.quantile(0.75) - price_based_illiq.quantile(0.25)
    iqr_pb = iqr_pb.where(iqr_pb != 0, 1e-6)
    price_based_illiq_scaled = price_based_illiq * (1 / iqr_pb)

    # Z-score all components to normalize their scales
    z_illiq_mom = ZSCORE(illiq_mom).ffill().fillna(0)
    z_usdrub_trend = ZSCORE(usdrub_trend).ffill().fillna(0)
    z_volume_surge_ratio = ZSCORE(volume_surge_ratio).ffill().fillna(0)
    z_price_based_illiq = ZSCORE(price_based_illiq_scaled).ffill().fillna(0)

    # Dynamically weight factors by inverse historical standard deviation (less volatile = higher weight)
    # This addresses 'signal_combination_weighting' by making weights adaptive.
    # Using a small epsilon to avoid division by zero for std.
    illiq_mom_weight = 1 / z_illiq_mom.std().where(z_illiq_mom.std() != 0, 1e-6)
    usdrub_trend_weight = 1 / z_usdrub_trend.std().where(z_usdrub_trend.std() != 0, 1e-6)
    volume_surge_weight = 1 / z_volume_surge_ratio.std().where(z_volume_surge_ratio.std() != 0, 1e-6)
    price_based_illiq_weight = 1 / z_price_based_illiq.std().where(z_price_based_illiq.std() != 0, 1e-6)

    # Combine illiquidity momentum, USDRUB trend, volume surge, and new price-based illiquidity using dynamic weights
    # Aligns with 'factor_combination_method' and uses robust NaN handling ('fill_na_strategy').
    combined_factor = (z_illiq_mom * illiq_mom_weight) + \
                      (z_usdrub_trend * usdrub_trend_weight) + \
                      (z_volume_surge_ratio * volume_surge_weight) + \
                      (z_price_based_illiq * price_based_illiq_weight) # Added new component

    # Rank the combined factor cross-sectionally. Higher rank implies stronger illiquidity increase,
    # positive USDRUB trend, and/or higher volume surge, which could be associated with future performance.
    return RANK(combined_factor)