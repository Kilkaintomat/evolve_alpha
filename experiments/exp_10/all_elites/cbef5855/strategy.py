from __future__ import annotations

import pandas as pd

from helper import DECAYLINEAR, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")  # дневные доходности бумаг
    value = panel["value"].unstack("secid")  # дневной оборот в рублях
    turnover = panel["turnover"].unstack("secid") # shares traded / shares outstanding

    # Tunable window lengths for illiquidity momentum
    ILLIQ_MOM_LONG_WINDOW = 120  # Tunable long window for illiquidity momentum, e.g., 6 months
    ILLIQ_MOM_SHORT_WINDOW = 30  # Tunable short window for illiquidity momentum, e.g., 1.5 months
    MIN_IQR = 1e-5  # Minimum Interquartile Range to prevent division by zero or extreme scaling
    EPSILON = 1e-9 # Small constant to prevent division by zero in illiquidity calculation

    # Calculate Amihud illiquidity: |return| per ruble of volume
    # Using EPSILON to prevent division by zero and ensure numerical stability.
    illiq_unscaled = ret.abs() / (value + EPSILON)

    # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
    # This makes the illiquidity metric more comparable across different periods and securities.
    iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
    # Ensure IQR is not zero or extremely small to prevent division by zero or excessive scaling.
    iqr = iqr.clip(lower=MIN_IQR)
    illiq = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization

    # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
    # Using tunable windows for long and short terms, and DECAYLINEAR for both to ensure consistent smoothing.
    long_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_LONG_WINDOW)  # Декайно-взвешенная средняя неликвидность за более долгий период
    short_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_SHORT_WINDOW)  # Декайно-взвешенная средняя неликвидность за короткий период

    # The factor is the difference, indicating if illiquidity is increasing (positive) or decreasing (negative)
    # A positive value suggests illiquidity has increased over the long term relative to the short term.
    illiq_mom = long_term_illiq_mean - short_term_illiq_mean

    # --- Market Turnover Component (NEW) ---
    # Introduce a new component based on market turnover, as an orthogonal signal.
    decay_turnover_window = 20 # Tunable decay window for market turnover component
    market_turnover = DECAYLINEAR(turnover, decay_turnover_window)

    # --- Combined Factor ---
    # Z-score normalize both components to ensure fair contribution.
    # Combine illiquidity momentum and market turnover. Equal weights are used initially.
    combined_factor = ZSCORE(illiq_mom) + ZSCORE(market_turnover)

    # Rank the combined factor cross-sectionally. Higher rank implies a stronger signal.
    return RANK(combined_factor)