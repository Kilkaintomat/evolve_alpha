from __future__ import annotations

import pandas as pd
import optuna

from helper import RANK, DECAYLINEAR, DELTA, ZSCORE, REGBETA

def entrypoint(panel: pd.DataFrame, trial: optuna.Trial | None = None) -> pd.DataFrame:
    # Ensure trial is available for hyperparameter tuning
    if trial is None:
        # Default values for local testing or when Optuna is not used
        ILLIQ_CALC_WINDOW = 30
        ILLIQ_MOM_LONG_DECAY = 250
        ILLIQ_MOM_SHORT_DECAY = 90
        ILLIQ_WEIGHT_VOLUME = 0.5
        USDRUB_TREND_WINDOW = 30
        USDRUB_WEIGHT = 0.5
        USDRUB_LAG = 8
        VOL_SURGE_SHORT_WINDOW = 15
        VOL_SURGE_LONG_WINDOW = 70
        VOL_SURGE_WEIGHT = 0.2
        BETA_WINDOW = 60 # Default beta window for macro factor beta neutralization
    else:
        # Tunable decay lengths for illiquidity momentum and base illiquidity calculation
        # These parameters are exposed for optimization to improve signal responsiveness and stability.
        ILLIQ_CALC_WINDOW = trial.suggest_int("ILLIQ_CALC_WINDOW", 10, 90) # Tunable window for calculating the base illiquidity momentum, expanded range
        ILLIQ_MOM_LONG_DECAY = trial.suggest_int("ILLIQ_MOM_LONG_DECAY", 100, 300) # Tunable long decay window for illiquidity momentum, expanded range
        ILLIQ_MOM_SHORT_DECAY = trial.suggest_int("ILLIQ_MOM_SHORT_DECAY", 20, 120) # Tunable short decay window for illiquidity momentum, expanded range
        ILLIQ_WEIGHT_VOLUME = trial.suggest_float("ILLIQ_WEIGHT_VOLUME", 0.1, 0.9) # Tunable weight for combining value-based and volume-based illiquidity
        USDRUB_TREND_WINDOW = trial.suggest_int("USDRUB_TREND_WINDOW", 15, 60) # Tunable window for calculating the USDRUB trend, expanded range
        USDRUB_WEIGHT = trial.suggest_float("USDRUB_WEIGHT", 0.1, 0.9) # Tunable weight for USDRUB trend in the combined factor
        USDRUB_LAG = trial.suggest_int("USDRUB_LAG", 1, 15) # Tunable lag for USDRUB returns to capture delayed impact, expanded range
        VOL_SURGE_SHORT_WINDOW = trial.suggest_int("VOL_SURGE_SHORT_WINDOW", 10, 30) # Tunable short window for volume surge
        VOL_SURGE_LONG_WINDOW = trial.suggest_int("VOL_SURGE_LONG_WINDOW", 30, 120) # Tunable long window for volume surge, expanded range
        VOL_SURGE_WEIGHT = trial.suggest_float("VOL_SURGE_WEIGHT", 0.05, 0.5) # Tunable weight for volume surge in the combined factor
        BETA_WINDOW = trial.suggest_int("BETA_WINDOW", 40, 80) # Tunable window for REGBETA calculation, adopted from Parent 2

    ret = panel["ret"].unstack("secid")  # дневные доходности бумаг
    value = panel["value"].unstack("secid")  # дневной оборот в рублях
    volume = panel["volume"].unstack("secid") # дневной объем в акциях
    usdrub = panel["usdrub"].unstack("secid") # курс доллар-рубль как макро-фактор
    mkt = panel["mkt_ret"].groupby(level="begin").first() # Market return for beta neutralization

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

    # Calculate USDRUB daily returns for macro conditioning, using a tunable lag
    usdrub_returns = DELTA(usdrub, USDRUB_LAG) / usdrub.shift(USDRUB_LAG)
    
    # Calculate a decay-weighted trend for USDRUB with a tunable window
    usdrub_trend_raw = DECAYLINEAR(usdrub_returns, USDRUB_TREND_WINDOW)
    
    # Beta-neutralize the USDRUB trend against the market return
    # This aims to isolate the idiosyncratic macro signal from market-wide movements, leveraging the 'missing_beta_neutralization' insight.
    # We use REGBETA with the market return (mkt) and then subtract the market-driven component.
    usdrub_trend_beta = REGBETA(usdrub_trend_raw, mkt, BETA_WINDOW)
    usdrub_trend_neutralized = usdrub_trend_raw.sub(usdrub_trend_beta.shift(1).mul(mkt, axis=0)) # Beta-neutralization with lagged beta
    
    # Calculate volume surge: normalized difference between short-term and long-term decaying average volume.
    # Using DECAYLINEAR for smoothing.
    short_term_volume = DECAYLINEAR(value, VOL_SURGE_SHORT_WINDOW)
    long_term_volume = DECAYLINEAR(value, VOL_SURGE_LONG_WINDOW)
    # Normalizing the difference by the absolute long-term volume to make it comparable across securities
    volume_surge = (short_term_volume - long_term_volume) / long_term_volume.abs().where(long_term_volume != 0, 1e-6)

    # Combine illiquidity momentum with the USDRUB trend and volume surge using tunable weights
    # All components are Z-scored to ensure they contribute proportionally.
    # Replaced harmful interaction term with a clearer additive structure and beta-neutralized USDRUB trend.
    combined_factor = ZSCORE(illiq_mom) + \
                      USDRUB_WEIGHT * ZSCORE(usdrub_trend_neutralized.ffill().fillna(0)) + \
                      VOL_SURGE_WEIGHT * ZSCORE(volume_surge.ffill().fillna(0))

    # Rank the combined factor cross-sectionally. Higher rank implies stronger illiquidity increase
    # and/or positive USDRUB trend, and/or higher volume surge, which could be associated with future performance.
    return RANK(combined_factor)