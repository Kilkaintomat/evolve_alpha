from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR, ZSCORE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")  # дневные доходности бумаг
    value = panel["value"].unstack("secid")  # дневной оборот в рублях
    volume = panel["volume"].unstack("secid")  # дневной объем в штуках

    # Tunable window lengths for illiquidity momentum
    # Exposed for optimization to capture dynamic market behaviors.
    ILLIQ_MOM_LONG_WINDOW = 120  # Tunable long window for illiquidity momentum
    ILLIQ_MOM_SHORT_WINDOW = 30  # Tunable short window for illiquidity momentum
    ILLIQ_MOM_WEIGHT = 0.6  # Tunable weight for illiquidity momentum in the combined factor

    # Tunable window lengths for volume surge
    # Exposed for optimization to capture dynamic market behaviors.
    VOL_SURGE_LONG_WINDOW = 60  # Tunable long window for volume surge
    VOL_SURGE_SHORT_WINDOW = 5  # Tunable short window for volume surge
    VOL_SURGE_WEIGHT = 0.4  # Tunable weight for volume surge in the combined factor

    # Calculate Amihud illiquidity: |return| per ruble of volume
    # Handle division by zero by using .where(value > 0) to avoid infinite values.
    illiq_unscaled = ret.abs() / value.where(value > 0)  # |доходность| на рубль оборота (защита от нулевого оборота)

    # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
    # This makes the illiquidity metric more comparable across different periods and securities.
    iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
    # Ensure IQR is not zero or extremely small to prevent division by zero or excessive scaling.
    iqr = iqr.where(iqr != 0, 1e-6)  # Use a small epsilon if IQR is zero
    illiq = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization

    # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
    # Using tunable windows for long and short terms, and DECAYLINEAR for both to ensure consistent smoothing.
    long_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_LONG_WINDOW)  # Декайно-взвешенная средняя неликвидность за более долгий период
    short_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_SHORT_WINDOW)  # Декайно-взвешенная средняя неликвидность за короткий период

    # The illiquidity momentum factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
    illiq_mom = long_term_illiq_mean - short_term_illiq_mean

    # Calculate volume surge: short-term decaying average volume minus long-term average volume
    # This new mechanism explores combining illiquidity with volume dynamics.
    short_term_vol_dc = DECAYLINEAR(volume, VOL_SURGE_SHORT_WINDOW)  # Decaying average for short-term volume
    long_term_vol_dc = DECAYLINEAR(volume, VOL_SURGE_LONG_WINDOW)  # Decaying average for long-term volume

    vol_surge = short_term_vol_dc - long_term_vol_dc  # Volume surge factor

    # Normalize components using ZSCORE before combination to ensure balanced contribution.
    # Fill NaN with 0 after Z-scoring to avoid propagating NaNs and ensure neutral contribution.
    zscored_illiq_mom = ZSCORE(illiq_mom).fillna(0)
    zscored_vol_surge = ZSCORE(vol_surge).fillna(0)

    # Combine illiquidity momentum and volume surge using tunable weights.
    # This addresses the 'feature_combination_strategy' insight by allowing weighted sums.
    factor = (ILLIQ_MOM_WEIGHT * zscored_illiq_mom) + (VOL_SURGE_WEIGHT * zscored_vol_surge)

    # Rank the combined factor cross-sectionally. Higher rank implies stronger signal.
    return RANK(factor)