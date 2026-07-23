from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR, ZSCORE, TS_MEAN, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Tunable Parameters for all factors ---
    # Illiquidity Momentum Parameters
    # Parameterized decay windows for illiquidity calculation and momentum
    ILLIQ_CALC_WINDOW_PARAM = 20  # Tunable window for calculating base illiquidity
    ILLIQ_MOM_LONG_DECAY_PARAM = 120  # Tunable long-term decay window for illiquidity momentum
    ILLIQ_MOM_SHORT_DECAY_PARAM = 30  # Tunable short-term decay window for illiquidity momentum

    # Volume Surge Parameters
    VOLUME_SURGE_SHORT_WINDOW_PARAM = 5  # Short window for volume surge
    VOLUME_SURGE_LONG_WINDOW_PARAM = 49  # Long window for volume surge

    # Echo Momentum Parameters
    ECHO_MOMENTUM_SHORT_SHIFT_PARAM = 126  # Shift for the short end of echo momentum
    ECHO_MOMENTUM_LONG_SHIFT_PARAM = 252  # Shift for the long end of echo momentum
    BETA_WINDOW_PARAM = 252  # Window for beta estimation
    LAG_BETA_PARAM = 1  # Lag for applying estimated beta

    # MA Crossover Momentum Parameters
    MA_FAST_WINDOW_PARAM = 20  # Fast window for MA crossover momentum
    MA_SLOW_WINDOW_PARAM = 60  # Slow window for MA crossover momentum

    # Weights for combining the ranked factors
    ILLIQ_WEIGHT = 0.2  # Weight for the illiquidity momentum factor
    SURGE_WEIGHT = 0.3  # Weight for the volume surge factor
    ECHO_WEIGHT = 0.2  # Weight for the echo momentum factor
    MA_WEIGHT = 0.3  # Weight for the MA crossover factor

    # --- Illiquidity Momentum Factor ---
    ret = panel["ret"].unstack("secid")  # Daily returns
    value = panel["value"].unstack("secid")  # Daily turnover in rubles

    # Calculate Amihud illiquidity: |return| per ruble of value
    # Handled division by zero by using .where(value > 0) to avoid infinite values.
    illiq_unscaled = ret.abs() / value.where(value > 0)  # |return| per ruble of turnover

    # Dynamically scale illiquidity by the inverse of its interquartile range (IQR)
    # This makes the illiquidity metric more comparable across different periods and securities.
    iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
    # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is.
    iqr = iqr.where(iqr != 0, 1e-6)
    illiq_scaled = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization

    # Apply DECAYLINEAR to the scaled illiquidity over the `ILLIQ_CALC_WINDOW_PARAM`
    illiq = DECAYLINEAR(illiq_scaled, ILLIQ_CALC_WINDOW_PARAM)

    # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
    long_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_LONG_DECAY_PARAM)
    short_term_illiq_mean = DECAYLINEAR(illiq, ILLIQ_MOM_SHORT_DECAY_PARAM)

    illiq_mom = long_term_illiq_mean - short_term_illiq_mean

    # Apply ZSCORE normalization to the illiquidity momentum term.
    illiq_mom_zscored = ZSCORE(illiq_mom)
    rank_illiq = RANK(illiq_mom_zscored)

    # --- Volume Surge Factor ---
    vol = panel["volume"].unstack("secid")
    surge = TS_MEAN(vol, VOLUME_SURGE_SHORT_WINDOW_PARAM) / TS_MEAN(vol, VOLUME_SURGE_LONG_WINDOW_PARAM)
    rank_surge = RANK(surge)

    # --- Echo Momentum Factor ---
    px = panel["adj_close"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")

    beta = REGBETA(ret, mkt_ret, BETA_WINDOW_PARAM).shift(LAG_BETA_PARAM)
    residual_ret = ret - beta * mkt_ret
    residual_px = (1 + residual_ret).cumprod()

    echo = residual_px.shift(ECHO_MOMENTUM_SHORT_SHIFT_PARAM) / residual_px.shift(ECHO_MOMENTUM_LONG_SHIFT_PARAM) - 1.0
    rank_echo = RANK(echo)

    # --- MA Crossover Momentum Factor ---
    fast_ma = EMA(px, MA_FAST_WINDOW_PARAM)
    slow_ma = EMA(px, MA_SLOW_WINDOW_PARAM)
    ma_momentum_signal = fast_ma / slow_ma - 1.0
    rank_ma_momentum = RANK(ma_momentum_signal)

    # --- Combined Factor ---
    # Combine all ranked factors using weighted sum.
    combined_factor = (
        ILLIQ_WEIGHT * rank_illiq +
        SURGE_WEIGHT * rank_surge +
        ECHO_WEIGHT * rank_echo +
        MA_WEIGHT * rank_ma_momentum
    )

    return combined_factor