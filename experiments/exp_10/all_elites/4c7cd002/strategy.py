from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")  # дневные доходности бумаг
    value = panel["value"].unstack("secid")  # дневной оборот в рублях
    turnover = panel["turnover"].unstack("secid") # дневной коэффициент оборота (объем / акции в обращении)

    # Tunable window lengths for illiquidity momentum
    ILLIQ_MOM_LONG_WINDOW = 120  # Tunable long window for illiquidity momentum, e.g., 6 months
    ILLIQ_MOM_SHORT_WINDOW = 30  # Tunable short window for illiquidity momentum, e.g., 1.5 months
    ILLIQ_AMIHUD_WEIGHT = 0.5 # Tunable weight for Amihud illiquidity component in the blend

    # Calculate Amihud illiquidity: |return| per ruble of volume
    # Handle division by zero by using .where(value > 0) to avoid infinite values.
    # This directly addresses the 'division_by_zero_handling' insight, ensuring robustness.
    illiq_amihud_unscaled = ret.abs() / value.where(value > 0)  # |доходность| на рубль оборота (защита от нулевого оборота)

    # Dynamically scale Amihud illiquidity by the inverse of its interquartile range (IQR)
    # This makes the illiquidity metric more comparable across different periods and securities.
    # This addresses the 'dynamic_scaling_mechanism' insight, making the scaling adaptive.
    iqr_amihud = illiq_amihud_unscaled.quantile(0.75) - illiq_amihud_unscaled.quantile(0.25)
    # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is.
    iqr_amihud = iqr_amihud.where(iqr_amihud != 0, 1e-6)
    illiq_amihud = illiq_amihud_unscaled * (1 / iqr_amihud)  # Scale illiquidity by 1/IQR for normalization

    # Calculate Illiquidity Turnover Ratio: |return| per turnover %.
    # This is a new mechanism to capture illiquidity from a different angle, addressing 'new_mechanism_exploration'.
    illiq_turnover_unscaled = ret.abs() / turnover.where(turnover > 0) # |доходность| на процент оборота

    # Dynamically scale Illiquidity Turnover Ratio by its IQR.
    iqr_turnover = illiq_turnover_unscaled.quantile(0.75) - illiq_turnover_unscaled.quantile(0.25)
    iqr_turnover = iqr_turnover.where(iqr_turnover != 0, 1e-6)
    illiq_turnover = illiq_turnover_unscaled * (1 / iqr_turnover) # Scale illiquidity turnover by 1/IQR

    # Combine and rank the two illiquidity components before further processing.
    # Ranking before combining ensures that each component contributes equally cross-sectionally.
    combined_illiq_ranked = RANK(illiq_amihud) * ILLIQ_AMIHUD_WEIGHT + RANK(illiq_turnover) * (1 - ILLIQ_AMIHUD_WEIGHT)

    # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
    # Using tunable windows for long and short terms.
    # This aims to capture trends in illiquidity rather than just its level.
    long_term_illiq_mean = DECAYLINEAR(combined_illiq_ranked, ILLIQ_MOM_LONG_WINDOW)  # Средняя неликвидность за более долгий период
    # Replaced TS_MEAN with DECAYLINEAR for the short-term average to introduce smoother weighting.
    short_term_illiq_mean = DECAYLINEAR(combined_illiq_ranked, ILLIQ_MOM_SHORT_WINDOW)  # Декайно-взвешенная средняя неликвидность за короткий период

    # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
    # A positive value suggests illiquidity has increased over the long term relative to the short term.
    # This mechanism captures illiquidity trends, aiming for better predictive power.
    illiq_mom = long_term_illiq_mean - short_term_illiq_mean

    # Rank the illiquidity momentum cross-sectionally. Higher rank implies stronger illiquidity increase,
    # which could potentially be associated with future underperformance or illiquidity premium.
    # Ranking ensures cross-sectional comparability.
    return RANK(illiq_mom)