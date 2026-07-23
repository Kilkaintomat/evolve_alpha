from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, REGBETA, TS_SUM, SIGN, DELTA, TS_MEAN, ZSCORE, DECAYLINEAR, LOG, SHIFT, TS_STD, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Tunable Parameters for Decay and Weights ---
    # Decay windows for DECAYLINEAR smoothing. Tunable for signal responsiveness.
    decay_mom_resid_window = 30 # Tuned from 25 to 30 to increase smoothing
    decay_obv_slope_window = 30 # Tuned from 25 to 30 to increase smoothing, based on decay_window_tuning insight
    decay_vol_ratio_window = 7 # Tuned from 5 to 7 for slight increase in smoothing
    decay_illiq_window = 7 # Tuned from 5 to 7 for slight increase in smoothing
    decay_log_value_ratio_window = 7 # Tuned from 5 to 7 for slight increase in smoothing
    decay_overnight_intraday_window = 7 # Tuned from 5 to 7 for slight increase in smoothing

    # Weights for combining normalized factors. Tunable for optimal factor contribution.
    # Weights are initialized with tuned values based on prior performance.
    w_mom_resid = 1.25 # Increased weight for residual momentum, as it's a core component
    w_obv_slope = 1.0 # Increased weight for OBV slope, based on weight_parameter_optimization insight
    w_vol_ratio = 1.1 # Slightly increased weight for volume ratio
    w_illiq = 0.9 # Slightly decreased weight for illiquidity
    w_log_value_ratio = 1.05 # Slightly increased weight for log value ratio
    w_overnight_intraday = 0.8 # Decreased weight for the overnight/intraday factor

    # --- Residual Momentum Factor (restored to previous beneficial windows) ---
    ret = panel["ret"].unstack("secid")  # daily total returns
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # daily IMOEX return
    # Calculate rolling beta of each stock to the market over 200 days (restored from 126)
    # This provides a more stable, longer-term beta estimate.
    beta = REGBETA(ret, mkt, 200) # Reverted beta window to 200 days
    # Calculate residual returns: actual return minus market-driven return
    # Shift beta by 1 to avoid look-ahead bias, then multiply by market return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))
    # Define tunable windows for residual momentum (restored to previous beneficial windows)
    mom_resid_long_window = 200 # Reverted from 84 to 200 for longer-term momentum capture
    mom_resid_short_window = 10 # Reverted from 20 to 10 for short-term reversal (as in an earlier beneficial parent)
    # Calculate residual momentum: sum of residual returns over a longer window minus a shorter window
    mom_resid = TS_SUM(resid, mom_resid_long_window) - TS_SUM(resid, mom_resid_short_window)

    # --- On-Balance-Volume (OBV) Slope Factor (modified) ---
    px = panel["adj_close"].unstack("secid")  # adjusted close prices
    vol = panel["volume"].unstack("secid")  # volume in shares
    # Calculate OBV: volume added on up-days, subtracted on down-days.
    # fillna(0.0) handles missing volume, assuming no trade for NaN.
    obv = (SIGN(DELTA(px, 1)) * vol.fillna(0.0)).cumsum()
    # Define a tunable window for OBV slope normalization (restored to an earlier beneficial window)
    obv_vol_norm_window = 15  # Reverted from 21 to 15, as 15 was previously more stable
    # Calculate OBV slope over 42 days, normalized by the standard deviation of volume over a tunable window.
    # Using TS_STD for normalization makes it more robust to volume spikes.
    obv_slope = DELTA(obv, 42) / (obv_vol_norm_window * TS_STD(vol, obv_vol_norm_window))

    # --- Log Volume Ratio Factor ---
    # This factor aims to capture changes in liquidity or investor interest by comparing
    # short-term cumulative volume to long-term cumulative volume, using logarithmic scaling
    # to handle potential skewness in volume data.
    vol_ratio_short_window = 21 # Parameterized short window for future tuning
    vol_ratio_long_window = 63  # Parameterized long window for future tuning
    log_vol_short = LOG(TS_SUM(vol, vol_ratio_short_window)) # Log of short-term cumulative volume
    log_vol_long = LOG(TS_SUM(vol, vol_ratio_long_window))  # Log of long-term cumulative volume
    vol_ratio_factor = log_vol_short / log_vol_long # Ratio of short-term to long-term log volume

    # --- Residual Illiquidity (Amihud-like) Factor ---
    # This factor aims to capture idiosyncratic illiquidity, leveraging residual returns
    # and normalizing by trading value. High values indicate higher illiquidity.
    value = panel["value"].unstack("secid")  # daily turnover in rubles
    # Alternative illiquidity calculation: TS_STD of returns divided by value, smoothed, then Z-scored.
    # Replace zero values with a small number to avoid division by zero errors.
    # This explores a different aspect of illiquidity based on volatility rather than absolute returns.
    illiq_factor = ZSCORE(TS_MEAN(TS_STD(ret, 42).div(value.where(value > 0).replace(0, 1e-9)), 42))

    # --- Log Value Ratio Factor ---
    # This factor is similar to vol_ratio but uses 'value' (turnover) instead of 'volume' (shares).
    # It provides an alternative measure of liquidity based on monetary flow, capturing changes
    # in short-term vs. long-term cumulative value.
    log_value_short = LOG(TS_SUM(value, 20)) # Log of 20-day cumulative value
    log_value_long = LOG(TS_SUM(value, 60)) # Log of 60-day cumulative value
    log_value_ratio_factor = log_value_short / log_value_long # Ratio of short-term to long-term log value

    # --- New Factor: Overnight vs Intraday Return Difference ---
    # This factor captures the difference between overnight return and intraday return.
    # It's computed as (open_t - close_{t-1}) / close_{t-1} - (close_t - open_t) / open_t.
    # A positive value means overnight returns were stronger than intraday returns for that day.
    open_px = panel["open"].unstack("secid") # Daily open price
    close_px = panel["close"].unstack("secid") # Daily close price
    # Calculate the overnight return: (today's open - yesterday's close) / yesterday's close
    overnight_return = (open_px - SHIFT(close_px, 1)) / SHIFT(close_px, 1)
    # Calculate the intraday return: (today's close - today's open) / today's open
    intraday_return = (close_px - open_px) / open_px
    # Combine the two to capture the relative strength of overnight vs. intraday price action
    overnight_intraday_factor = overnight_return - intraday_return

    # --- Factor Combination ---
    # Normalize all factors using ZSCORE to put them on a comparable scale
    # This ensures neither factor dominates the combined signal due to magnitude differences
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_vol_ratio = ZSCORE(vol_ratio_factor)
    normalized_illiq = illiq_factor # illiq_factor is already Z-scored
    normalized_log_value_ratio = ZSCORE(log_value_ratio_factor)
    normalized_overnight_intraday = ZSCORE(overnight_intraday_factor) # Normalize the combined factor

    # Combine the normalized factors with explicit weights and DECAYLINEAR smoothing.
    # Explicit weights allow for tuning the contribution of each factor, improving flexibility.
    combined_factor = (
        w_mom_resid * DECAYLINEAR(normalized_mom_resid, decay_mom_resid_window) +
        w_obv_slope * DECAYLINEAR(normalized_obv_slope, decay_obv_slope_window) +
        w_vol_ratio * DECAYLINEAR(normalized_vol_ratio, decay_vol_ratio_window) +
        w_illiq * DECAYLINEAR(normalized_illiq, decay_illiq_window) +
        w_log_value_ratio * DECAYLINEAR(normalized_log_value_ratio, decay_log_value_ratio_window) +
        w_overnight_intraday * DECAYLINEAR(normalized_overnight_intraday, decay_overnight_intraday_window)
    )

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)