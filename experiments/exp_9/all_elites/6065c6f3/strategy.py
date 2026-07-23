from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, TS_SUM, ZSCORE, EMA, DELTA, SIGN, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Inputs --- #
    adj_close = panel["adj_close"].unstack("secid")  # Adjusted close prices for momentum-like calculations
    ret = panel["ret"].unstack("secid")  # daily total returns
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # daily IMOEX return
    volume = panel["volume"].unstack("secid")  # Trading volume in shares
    value = panel["value"].unstack("secid")    # Ruble turnover on the bar

    # --- Residual Momentum Factor --- #
    # Tunable window for REGBETA to adapt to market conditions
    beta_window = 126
    # Calculate rolling beta of each stock to the market over `beta_window` days
    beta = REGBETA(ret, mkt, beta_window)
    # Calculate residual returns: actual return minus market-driven return
    # Shift beta by 1 to avoid look-ahead bias, then multiply by market return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))

    # Tunable long window for residual momentum, captures longer-term trends
    long_mom_window = 126
    # Tunable short window for residual momentum, avoids short-term reversals
    short_mom_window = 21
    # Calculate residual momentum: sum of residual returns over a longer window
    # minus the sum over a shorter window to capture longer-term trends.
    mom_resid = TS_SUM(resid, long_mom_window) - TS_SUM(resid, short_mom_window)

    # --- Volume and Value Pressure Factor --- #
    # Tunable short EMA window for recent volume activity
    ema_vol_short_window = 10
    # Tunable long EMA window for longer-term volume activity
    ema_vol_long_window = 50
    # Calculate EMA of volume to capture short-term and long-term liquidity trends
    ema_vol_short = EMA(volume, ema_vol_short_window)
    ema_vol_long = EMA(volume, ema_vol_long_window)

    # Tunable short EMA window for recent value activity
    ema_val_short_window = 10
    # Tunable long EMA window for longer-term value activity
    ema_val_long_window = 50
    # Calculate EMA of value to capture short-term and long-term turnover trends
    ema_val_short = EMA(value, ema_val_short_window)
    ema_val_long = EMA(value, ema_val_long_window)

    # Volume pressure: ratio of short-term to long-term EMA volume
    volume_pressure = ema_vol_short / ema_vol_long
    # Value pressure: ratio of short-term to long-term EMA value
    value_pressure = ema_val_short / ema_val_long

    # --- Factor Combination --- #
    # Normalize all sub-factors using ZSCORE to put them on a comparable scale
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_volume_pressure = ZSCORE(volume_pressure)
    normalized_value_pressure = ZSCORE(value_pressure)

    # Define tunable decay windows for DECAYLINEAR for flexible weighting
    mom_decay_window = 20
    vol_decay_window = 10
    val_decay_window = 10

    # Combine the normalized factors with DECAYLINEAR applied to all.
    # This introduces dynamic weighting, emphasizing more recent insights from each factor.
    combined_factor = (
        normalized_mom_resid * mom_decay_window + # Weight residual momentum with its decay window
        normalized_volume_pressure * vol_decay_window + # Weight volume pressure with its decay window
        normalized_value_pressure * val_decay_window # Weight value pressure with its decay window
    )

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)