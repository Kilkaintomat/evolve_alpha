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
    ILLIQ_MOM_LONG_WINDOW = 150  # Tunable long window for illiquidity momentum
    ILLIQ_MOM_SHORT_WINDOW = 40  # Tunable short window for illiquidity momentum
    USDRUB_TREND_WINDOW = 35 # Tunable window for calculating the USDRUB trend
    BRENT_TREND_WINDOW = 35 # Tunable window for calculating the Brent trend
    RUONIA_TREND_WINDOW = 35 # Tunable window for calculating the RUONIA trend
    USDRUB_LAG = 5 # Tunable lag for USDRUB returns to capture delayed impact
    BRENT_LAG = 5 # Tunable lag for Brent returns
    RUONIA_LAG = 5 # Tunable lag for RUONIA returns
    VOL_SURGE_SHORT_WINDOW = 25 # Tunable short window for volume surge
    VOL_SURGE_LONG_WINDOW = 70 # Tunable long window for volume surge
    SHORT_TERM_MOM_WINDOW = 10 # Tunable window for a new short-term momentum factor

    # Tunable weights for combining different factor components. These are now explicit and tunable.
    ILLIQ_MOM_WEIGHT = 0.4 # Tunable weight for illiquidity momentum
    MACRO_FACTOR_WEIGHT = 0.3 # Aggregate weight for all macro factors
    BRENT_SUB_WEIGHT = 0.3 # Sub-weight for Brent within macro factors
    RUONIA_SUB_WEIGHT = 0.25 # Sub-weight for RUONIA within macro factors
    USDRUB_SUB_WEIGHT = 0.45 # Sub-weight for USDRUB within macro factors
    VOL_SURGE_WEIGHT = 0.2 # Tunable weight for volume surge
    SHORT_TERM_MOM_WEIGHT = 0.1 # Tunable weight for the new short-term momentum factor

    # Calculate Amihud illiquidity: |return| per ruble of volume
    # Handle division by zero by using .where(value > 0) to avoid infinite values.
    illiq_unscaled = ret.abs() / value.where(value > 0)  # |доходность| на рубль оборота (защита от нулевого оборота)

    # Dynamically scale illiquidity by the inverse of its interquartile range (IQR) and blend with log transformation.
    # This makes the illiquidity metric more comparable across different periods and securities.
    iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
    # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is.
    iqr = iqr.where(iqr != 0, 1e-6)
    illiq_scaled_by_iqr = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization
    # Blend IQR-scaled illiquidity with a log transformation of unscaled illiquidity for robustness.
    # Clipping to lower bound to avoid log(0) issues.
    illiq = (illiq_scaled_by_iqr + LOG(illiq_unscaled.clip(lower=1e-6))) / 2

    # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
    # Using tunable windows for long and short terms.
    # DECAYLINEAR is used for both long and short averages for consistency and smoother weighting.
    long_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_LONG_WINDOW)
    short_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_SHORT_WINDOW)
    illiq_mom = long_term_illiq_mean - short_term_illiq_mean

    # Calculate USDRUB daily returns for macro conditioning, using a lag
    usdrub_returns = DELTA(usdrub, USDRUB_LAG) / usdrub.shift(USDRUB_LAG)
    usdrub_trend = DECAYLINEAR(usdrub_returns, USDRUB_TREND_WINDOW).fillna(method='ffill').fillna(0)

    # Calculate Brent daily returns for macro conditioning, using a lag
    brent_returns = DELTA(brent, BRENT_LAG) / brent.shift(BRENT_LAG)
    brent_trend = DECAYLINEAR(brent_returns, BRENT_TREND_WINDOW).fillna(method='ffill').fillna(0)

    # Calculate RUONIA daily returns for macro conditioning, using a lag
    ruonia_returns = DELTA(ruonia, RUONIA_LAG) / ruonia.shift(RUONIA_LAG)
    ruonia_trend = DECAYLINEAR(ruonia_returns, RUONIA_TREND_WINDOW).fillna(method='ffill').fillna(0)

    # Calculate volume surge: short-term decaying average volume over long-term decaying average volume.
    short_term_volume = DECAYLINEAR(value, VOL_SURGE_SHORT_WINDOW)
    long_term_volume = DECAYLINEAR(value, VOL_SURGE_LONG_WINDOW)
    volume_surge_ratio = short_term_volume / long_term_volume.where(long_term_volume != 0, 1e-6)

    # Calculate short-term momentum using decayed linear returns.
    short_term_mom = DECAYLINEAR(ret, SHORT_TERM_MOM_WINDOW).fillna(method='ffill').fillna(0)

    # Z-score all components to ensure proportional contribution.
    z_illiq_mom = ZSCORE(illiq_mom).fillna(0)
    z_usdrub_trend = ZSCORE(usdrub_trend).fillna(0)
    z_brent_trend = ZSCORE(brent_trend).fillna(0)
    z_ruonia_trend = ZSCORE(ruonia_trend).fillna(0)
    z_volume_surge_ratio = ZSCORE(volume_surge_ratio).fillna(0)
    z_short_term_mom = ZSCORE(short_term_mom).fillna(0)

    # Combine macro factors with their respective sub-weights, then normalize.
    total_macro_sub_weight = USDRUB_SUB_WEIGHT + BRENT_SUB_WEIGHT + RUONIA_SUB_WEIGHT
    total_macro_sub_weight = total_macro_sub_weight if total_macro_sub_weight > 1e-6 else 1.0

    combined_macro_factor = (
        (USDRUB_SUB_WEIGHT / total_macro_sub_weight) * z_usdrub_trend +
        (BRENT_SUB_WEIGHT / total_macro_sub_weight) * z_brent_trend +
        (RUONIA_SUB_WEIGHT / total_macro_sub_weight) * z_ruonia_trend
    )

    # Combine all individual factors using explicit, tunable weights.
    # This addresses the 'feature_combination_method' insight for better optimization.
    total_factor_weight = ILLIQ_MOM_WEIGHT + MACRO_FACTOR_WEIGHT + VOL_SURGE_WEIGHT + SHORT_TERM_MOM_WEIGHT
    total_factor_weight = total_factor_weight if total_factor_weight > 1e-6 else 1.0

    combined_factor = (
        (ILLIQ_MOM_WEIGHT / total_factor_weight) * z_illiq_mom +
        (MACRO_FACTOR_WEIGHT / total_factor_weight) * combined_macro_factor +
        (VOL_SURGE_WEIGHT / total_factor_weight) * z_volume_surge_ratio +
        (SHORT_TERM_MOM_WEIGHT / total_factor_weight) * z_short_term_mom
    )

    # Rank the combined factor cross-sectionally. Higher rank implies stronger illiquidity increase,
    # positive macro trends, higher volume surge, and/or positive short-term momentum.
    return RANK(combined_factor)