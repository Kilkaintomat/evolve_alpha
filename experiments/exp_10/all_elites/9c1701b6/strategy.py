from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR, DELTA, ZSCORE, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")  # daily returns
    value = panel["value"].unstack("secid")  # daily turnover in rubles
    usdrub = panel["usdrub"].unstack("secid") # USD/RUB exchange rate as macro-factor
    high = panel["high"].unstack("secid") # daily high price
    low = panel["low"].unstack("secid") # daily low price

    # Tunable window lengths for illiquidity momentum, USDRUB trend, volume surge, and Parkinson's volatility
    # These parameters are now exposed for optimization to improve signal responsiveness and stability.
    ILLIQ_MOM_LONG_WINDOW = 160  # Tunable long window for illiquidity momentum
    ILLIQ_MOM_SHORT_WINDOW = 45  # Tunable short window for illiquidity momentum
    USDRUB_TREND_WINDOW = 40 # Tunable window for calculating the USDRUB trend, slightly increased to smooth. (macro_conditioning_refinement)
    USDRUB_LAG = 7 # Tunable lag for USDRUB returns to capture delayed impact (macro_factor_lag_tuning)
    USDRUB_WEIGHT = 0.40 # Tunable weight for USDRUB trend in the combined factor
    VOL_SURGE_SHORT_WINDOW = 25 # Tunable short window for volume surge, to capture recent spikes
    VOL_SURGE_LONG_WINDOW = 70 # Tunable long window for volume surge, to establish a baseline
    VOL_SURGE_WEIGHT = 0.25 # Tunable weight for volume surge in the combined factor
    PARKINSON_VOL_WINDOW = 20 # Tunable window for smoothing Parkinson's volatility
    PARKINSON_VOL_WEIGHT = 0.15 # Tunable weight for Parkinson's volatility in the combined factor

    # Calculate Amihud illiquidity: |return| per ruble of volume
    # Handle division by zero by using .where(value > 0) to avoid infinite values.
    illiq_unscaled = ret.abs() / value.where(value > 0)  # |return| per ruble of turnover (zero turnover protection)

    # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
    # This makes the illiquidity metric more comparable across different periods and securities.
    iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
    # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is.
    iqr = iqr.where(iqr != 0, 1e-6)
    illiq = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization

    # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
    # Using tunable windows for long and short terms.
    # This aims to capture trends in illiquidity rather than just its level.
    # DECAYLINEAR is used for both long and short averages for consistency and smoother weighting.
    long_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_LONG_WINDOW)
    short_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_SHORT_WINDOW)
    illiq_mom = long_term_illiq_mean - short_term_illiq_mean

    # Calculate USDRUB daily returns for macro conditioning, using a tunable lag
    usdrub_returns = DELTA(usdrub, USDRUB_LAG) / usdrub.shift(USDRUB_LAG)
    # Calculate a decay-weighted trend for USDRUB with a tunable window
    # This integrates a macro factor, addressing the 'macro_conditioning' insight.
    usdrub_trend = DECAYLINEAR(usdrub_returns, USDRUB_TREND_WINDOW)

    # Calculate volume surge: short-term decaying average volume over long-term decaying average volume.
    # This captures abnormal volume activity.
    # Using DECAYLINEAR for smoothing.
    short_term_volume = DECAYLINEAR(value, VOL_SURGE_SHORT_WINDOW)
    long_term_volume = DECAYLINEAR(value, VOL_SURGE_LONG_WINDOW)
    volume_surge_ratio = short_term_volume / long_term_volume.where(long_term_volume != 0, 1e-6)

    # Calculate Parkinson's volatility as a path quality metric.
    # LOG(high/low) is a proxy for daily return range, smoothed using DECAYLINEAR.
    # This introduces a new, independent mechanism to the factor.
    parkinson_volatility = DECAYLINEAR(LOG(high / low), PARKINSON_VOL_WINDOW)

    # Normalize all components using ZSCORE before combining.
    # This ensures each component contributes proportionally to the final factor.
    zscored_illiq_mom = ZSCORE(illiq_mom).fillna(0)
    zscored_usdrub_trend = ZSCORE(usdrub_trend).fillna(0)
    zscored_volume_surge_ratio = ZSCORE(volume_surge_ratio).fillna(0)
    zscored_parkinson_volatility = ZSCORE(parkinson_volatility).fillna(0)

    # Combine illiquidity momentum, USDRUB trend, volume surge, and Parkinson's volatility using tunable weights.
    # NaN values are filled with 0 after Z-scoring to avoid bias from ffill and ensure a neutral contribution.
    combined_factor = (
        zscored_illiq_mom +
        USDRUB_WEIGHT * zscored_usdrub_trend +
        VOL_SURGE_WEIGHT * zscored_volume_surge_ratio +
        PARKINSON_VOL_WEIGHT * zscored_parkinson_volatility
    )

    # Rank the combined factor cross-sectionally. Higher rank implies stronger illiquidity increase,
    # positive USDRUB trend, higher volume surge, and/or higher Parkinson's volatility, which could
    # be associated with future performance.
    return RANK(combined_factor)