from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR, DELTA, ZSCORE, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")  # дневные доходности бумаг
    value = panel["value"].unstack("secid")  # дневной оборот в рублях
    usdrub = panel["usdrub"].unstack("secid") # курс доллар-рубль как макро-фактор
    brent = panel["brent"].unstack("secid") # цена Brent как макро-фактор
    ruonia = panel["ruonia"].unstack("secid") # RUONIA rate as a macro factor

    # Tunable window lengths for illiquidity momentum and USDRUB trend and volume surge
    # These parameters are now exposed for optimization to improve signal responsiveness and stability.
    ILLIQ_MOM_LONG_WINDOW = 150  # Tunable long window for illiquidity momentum, slightly reduced for responsiveness
    ILLIQ_MOM_SHORT_WINDOW = 40  # Tunable short window for illiquidity momentum, slightly reduced for responsiveness
    USDRUB_TREND_WINDOW = 35 # Tunable window for calculating the USDRUB trend, unchanged for stability
    BRENT_TREND_WINDOW = 35 # Tunable window for calculating the Brent trend, mirroring USDRUB for now
    RUONIA_TREND_WINDOW = 35 # Tunable window for calculating the RUONIA trend, mirroring others for now
    USDRUB_LAG = 3 # Tunable lag for USDRUB returns to capture delayed impact, allowing for more adaptive macro signal processing
    BRENT_LAG = 3 # Tunable lag for Brent returns, mirroring USDRUB for now
    RUONIA_LAG = 3 # Tunable lag for RUONIA returns, mirroring others for now
    USDRUB_WEIGHT = 0.3 # Tunable weight for USDRUB trend in the combined factor, slightly reduced for re-balancing
    BRENT_WEIGHT = 0.2 # Tunable weight for Brent trend, introduced for diversification
    RUONIA_WEIGHT = 0.15 # Tunable weight for RUONIA trend, introduced for diversification
    VOL_SURGE_SHORT_WINDOW = 25 # Tunable short window for volume surge, to capture recent spikes, unchanged
    VOL_SURGE_LONG_WINDOW = 70 # Tunable long window for volume surge, to establish a baseline, unchanged
    VOL_SURGE_WEIGHT = 0.25 # Tunable weight for volume surge in the combined factor, unchanged

    # Calculate Amihud illiquidity: |return| per ruble of volume
    # Handle division by zero by using .where(value > 0) to avoid infinite values.
    illiq_unscaled = ret.abs() / value.where(value > 0)  # |доходность| на рубль оборота (защита от нулевого оборота)

    # Dynamically scale illiquidity by the inverse of its interquartile range (IQR) and blend with log transformation.
    # This makes the illiquidity metric more comparable across different periods and securities.
    # This addresses the 'scaling_factor' insight by making the scaling adaptive and more robust.
    iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
    # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is.
    iqr = iqr.where(iqr != 0, 1e-6)
    illiq_scaled_by_iqr = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization
    # Blend IQR-scaled illiquidity with a log transformation of unscaled illiquidity for robustness.
    # Clipping to lower bound to avoid log(0) issues.
    illiq = (illiq_scaled_by_iqr + LOG(illiq_unscaled.clip(lower=1e-6))) / 2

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
    usdrub_returns = DELTA(usdrub, USDRUB_LAG) / usdrub.shift(USDRUB_LAG) # USDRUB_LAG is now tunable to optimize macro impact capture
    # Calculate a decay-weighted trend for USDRUB with a tunable window
    # This integrates a macro factor, addressing the 'macro_conditioning' insight.
    usdrub_trend = DECAYLINEAR(usdrub_returns, USDRUB_TREND_WINDOW).fillna(method='ffill').fillna(0)

    # Calculate Brent daily returns for macro conditioning, using a lag
    brent_returns = DELTA(brent, BRENT_LAG) / brent.shift(BRENT_LAG) # BRENT_LAG is introduced as a tunable lag for Brent
    # Calculate a decay-weighted trend for Brent with a tunable window
    # This integrates another macro factor, diversifying macro conditioning.
    brent_trend = DECAYLINEAR(brent_returns, BRENT_TREND_WINDOW).fillna(method='ffill').fillna(0)

    # Calculate RUONIA daily returns for macro conditioning, using a lag
    # RUONIA_LAG is introduced as a tunable lag for RUONIA.
    ruonia_returns = DELTA(ruonia, RUONIA_LAG) / ruonia.shift(RUONIA_LAG)
    # Calculate a decay-weighted trend for RUONIA with a tunable window
    # This integrates a new macro factor, further diversifying macro conditioning.
    ruonia_trend = DECAYLINEAR(ruonia_returns, RUONIA_TREND_WINDOW).fillna(method='ffill').fillna(0)

    # Calculate volume surge: short-term decaying average volume over long-term decaying average volume.
    # This captures abnormal volume activity, contributing to the 'new_mechanism_exploration' insight.
    # Using DECAYLINEAR for smoothing, consistent with 'decaylinear_consistency' insight.
    short_term_volume = DECAYLINEAR(value, VOL_SURGE_SHORT_WINDOW)
    long_term_volume = DECAYLINEAR(value, VOL_SURGE_LONG_WINDOW)
    volume_surge_ratio = short_term_volume / long_term_volume.where(long_term_volume != 0, 1e-6)

    # Calculate normalized weights based on the sum of specified weights
    total_macro_vol_weight = USDRUB_WEIGHT + BRENT_WEIGHT + RUONIA_WEIGHT + VOL_SURGE_WEIGHT
    # Ensure total_macro_vol_weight is not zero or too small to avoid division by zero
    total_macro_vol_weight = total_macro_vol_weight if total_macro_vol_weight > 1e-6 else 1.0

    # Combine illiquidity momentum, USDRUB trend, Brent trend, RUONIA trend, and volume surge using normalized weights
    # All components are Z-scored to ensure they contribute proportionally, addressing 'factor_combination_method'.
    # ffill().fillna(0) is used as a robust way to handle NaNs, addressing 'fill_na_strategy'.
    combined_factor = ZSCORE(illiq_mom) + \
                      (USDRUB_WEIGHT / total_macro_vol_weight) * ZSCORE(usdrub_trend) + \
                      (BRENT_WEIGHT / total_macro_vol_weight) * ZSCORE(brent_trend) + \
                      (RUONIA_WEIGHT / total_macro_vol_weight) * ZSCORE(ruonia_trend) + \
                      (VOL_SURGE_WEIGHT / total_macro_vol_weight) * ZSCORE(volume_surge_ratio.fillna(method='ffill').fillna(0))


    # Rank the combined factor cross-sectionally. Higher rank implies stronger illiquidity increase,
    # positive USDRUB trend, and/or higher volume surge, which could be associated with future performance.
    return RANK(combined_factor)