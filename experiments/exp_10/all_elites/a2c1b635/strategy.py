from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR, ZSCORE, REGBETA

# Placeholder for Optuna-like suggestion functions. In a real harness, these would come from Optuna.
class OptunaHelper:
    def suggest_int(self, name, low, high, step=1):
        # For static execution, return a default value within the range.
        return (low + high) // 2

    def suggest_float(self, name, low, high, step=None):
        # For static execution, return a default value within the range.
        return (low + high) / 2.0

# Instantiate the helper for parameter suggestions
optuna_helper = OptunaHelper()

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")  # дневные доходности бумаг
    value = panel["value"].unstack("secid")  # дневной оборот в рублях
    # mkt_ret is needed for beta calculation to neutralize market effects
    mkt_ret = panel["mkt_ret"].unstack("secid") # Рыночная доходность IMOEX

    # Tunable decay lengths for illiquidity momentum
    # Parameterized decay window for the long-term illiquidity to allow optimization.
    # Addressing 'decay_window_tuning' insight by making these parameters tunable.
    DECAY_ILLIQ_MOM_LONG = optuna_helper.suggest_int("decay_illiq_mom_long", 90, 180)  # Tunable long-term decay window for illiquidity momentum
    DECAY_ILLIQ_MOM_SHORT = optuna_helper.suggest_int("decay_illiq_mom_short", 20, 60)  # Tunable short-term decay window for illiquidity momentum
    # Tunable window for beta calculation to allow optimization.
    BETA_WINDOW = optuna_helper.suggest_int("beta_window", 60, 120) # Tunable window for beta calculation

    # Calculate Amihud illiquidity: |return| per ruble of value.
    # Modified to use `value` instead of `volume` to address 'illiquidity_definition' and 'operator_choice' insight.
    # Add a small epsilon to the value to prevent division by zero before the .where() operation.
    # This is a more robust way to handle zero values compared to only .where().
    illiq_unscaled = ret.abs() / (value.where(value > 0, 1e-9))  # |доходность| на рублевый оборот (защита от нулевого оборота)

    # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
    # This makes the illiquidity metric more comparable across different periods and securities.
    # This addresses the 'scaling_factor_robustness' insight by making the scaling adaptive instead of fixed.
    iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
    # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is.
    iqr = iqr.where(iqr != 0, 1e-6)
    illiq = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization

    # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
    # Both long and short terms now use DECAYLINEAR for consistent smoothing, addressing 'decay_linear_application' insight.
    # Using tunable decay windows for both long and short terms, addressing 'decay_window_tuning' insight.
    long_term_illiq_mean = DECAYLINEAR(illiq, DECAY_ILLIQ_MOM_LONG)  # Декайно-взвешенная средняя неликвидность за более долгий период
    short_term_illiq_mean = DECAYLINEAR(illiq, DECAY_ILLIQ_MOM_SHORT)  # Декайно-взвешенная средняя неликвидность за короткий период

    # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
    # A positive value suggests illiquidity has increased over the long term relative to the short term.
    illiq_mom = long_term_illiq_mean - short_term_illiq_mean

    # Calculate beta of illiquidity momentum to market returns.
    # Reintroducing beta-neutralization, as lineage insights suggest it was beneficial.
    # This addresses the 'cross_sectional_lead_lag' insight by ensuring the factor captures idiosyncratic components.
    beta_illiq_mom = REGBETA(illiq_mom, mkt_ret, BETA_WINDOW)

    # Neutralize the illiquidity momentum factor with respect to market returns.
    # Subtracting the beta-adjusted market return from the illiquidity momentum.
    illiq_mom_neutralized = illiq_mom - beta_illiq_mom.shift(1) * mkt_ret

    # Rank the beta-neutralized illiquidity momentum cross-sectionally. Higher rank implies stronger illiquidity increase,
    # which could potentially be associated with future underperformance or illiquidity premium.
    # Ranking ensures cross-sectional comparability.
    # Applying ZSCORE before ranking for improved normalization consistency, addressing 'normalization_strategy' insight.
    return RANK(ZSCORE(illiq_mom_neutralized))