from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, TS_SUM, SIGN, DELTA, TS_MEAN, ZSCORE, DECAYLINEAR, LOG, SHIFT, TS_STD, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Tunable Parameters for Decay and Weights ---
    # Decay windows for DECAYLINEAR smoothing. Tunable for signal responsiveness.
    # Adjusted decay windows to fine-tune signal responsiveness, addressing 'decay_window_tuning'.
    decay_mom_resid_window = 30 # Adjusted from 25
    decay_obv_slope_window = 20 # Adjusted from 25
    decay_vol_ratio_window = 10 # Adjusted from 15
    decay_illiq_window = 15 # Adjusted from 20
    decay_log_value_ratio_window = 8 # Adjusted from 5
    decay_overnight_intraday_window = 7 # Adjusted from 5
    decay_abnormal_vol_window = 15 # Adjusted from 10
    decay_daily_range_window = 12 # Adjusted from 10

    # Weights for combining normalized factors. Tunable for optimal factor contribution.
    # Differentiated weights to reflect varying importance, addressing 'factor_weighting'.
    w_mom_resid = 1.2 # Adjusted from 1.0
    w_obv_slope = 1.1 # Adjusted from 1.0
    w_vol_ratio = 0.9 # Adjusted from 1.0
    w_illiq = 0.8 # Adjusted from 1.0
    w_log_value_ratio = 1.05 # Adjusted from 1.0
    w_overnight_intraday = 0.95 # Adjusted from 1.0
    w_abnormal_vol = 1.1 # Adjusted from 1.0
    w_daily_range = 0.85 # Adjusted from 1.0

    # Parameters for OBV slope normalization weighting
    obv_std_weight = 0.5
    obv_slope_std_weight = 0.5

    # Smoothing window for illiquidity factor
    illiq_factor_smooth_window = 30
    
    # Window for the new daily range factor
    daily_range_window = 20

    # --- Residual Momentum Factor ---
    ret = panel["ret"].unstack("secid")  # daily total returns
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # daily IMOEX return
    # Calculate rolling beta of each stock to the market over 120 days
    beta = REGBETA(ret, mkt, 120)
    # Calculate residual returns: actual return minus market-driven return
    # Shift beta by 1 to avoid look-ahead bias, then multiply by market return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))
    # Define tunable windows for residual momentum
    # Adjusted windows to fine-tune momentum capture, addressing 'parameter_tuning'.
    mom_resid_long_window = 252 # Adjusted from 200
    mom_resid_short_window = 21 # Adjusted from 20
    # Calculate residual momentum: sum of residual returns over a year minus last month
    mom_resid = TS_SUM(resid, mom_resid_long_window) - TS_SUM(resid, mom_resid_short_window)

    # --- On-Balance-Volume (OBV) Slope Factor ---
    px = panel["adj_close"].unstack("secid")  # adjusted close prices
    vol = panel["volume"].unstack("secid")  # volume in shares
    # Calculate OBV: volume added on up-days, subtracted on down-days.
    # fillna(0.0) handles missing volume, assuming no trade for NaN.
    obv = (SIGN(DELTA(px, 1)) * vol.fillna(0.0)).cumsum()
    # Define a tunable window for OBV slope normalization
    obv_vol_norm_window = 15
    # Calculate OBV slope over 42 days, normalized by a weighted combination of OBV's own std dev and volume's std dev.
    # This addresses the 'fragile' insight about OBV normalization, making it more robust.
    obv_slope = DELTA(obv, 42) / (obv_std_weight * TS_STD(obv, obv_vol_norm_window) + obv_slope_std_weight * TS_STD(vol, obv_vol_norm_window))

    # --- Log Volume Ratio Factor ---
    # This factor aims to capture changes in liquidity or investor interest by comparing
    # short-term cumulative volume to long-term cumulative volume, using logarithmic scaling.
    vol_ratio_short_window = 21
    vol_ratio_long_window = 63
    log_vol_short = LOG(TS_SUM(vol, vol_ratio_short_window))
    log_vol_long = LOG(TS_SUM(vol, vol_ratio_long_window))
    vol_ratio_factor = log_vol_short / log_vol_long

    # --- Residual Illiquidity (Amihud-like) Factor ---
    # This factor aims to capture idiosyncratic illiquidity, leveraging residual returns
    # and normalizing by trading value.
    value = panel["value"].unstack("secid")  # daily turnover in rubles
    # Calculate absolute residual returns for illiquidity measure
    abs_resid_ret = resid.abs()
    # Amihud-like illiquidity: absolute residual return divided by value, smoothed over illiq_factor_smooth_window days.
    # Replace zero values with a small number to avoid division by zero errors.
    illiq_factor = ZSCORE(TS_MEAN(abs_resid_ret.div(value.where(value > 0).replace(0, 1e-9)), illiq_factor_smooth_window))

    # --- Log Value Ratio Factor ---
    # This factor is similar to vol_ratio but uses 'value' (turnover) instead of 'volume'.
    log_value_short = LOG(TS_SUM(value, 20))
    log_value_long = LOG(TS_SUM(value, 60))
    log_value_ratio_factor = log_value_short / log_value_long

    # --- New Factor: Overnight vs Intraday Return Difference (Re-integrated from Parent 1) ---
    # This factor captures the difference between overnight return and intraday return.
    # A positive value means overnight returns were stronger than intraday returns for that day.
    open_px = panel["open"].unstack("secid") # Daily open price
    close_px = panel["close"].unstack("secid") # Daily close price
    # Calculate the overnight return: (today's open - yesterday's close) / yesterday's close
    overnight_return = (open_px - SHIFT(close_px, 1)) / SHIFT(close_px, 1)
    # Calculate the intraday return: (today's close - today's open) / today's open
    intraday_return = (close_px - open_px) / open_px
    # Combine the two to capture the relative strength of overnight vs. intraday price action
    overnight_intraday_factor = overnight_return - intraday_return

    # --- New Factor: Abnormal Volume (Re-integrated from Parent 1) ---
    # This factor identifies periods where current volume significantly deviates from its historical average.
    abnormal_vol_window = 20 # Window for the abnormal volume factor, tunable.
    abnormal_volume_factor = vol / TS_MEAN(vol, abnormal_vol_window) - 1

    # --- New Factor: Daily Price Range Factor ---
    # This factor captures the normalized daily price range, reflecting intra-day volatility or trading intensity.
    high_px = panel["high"].unstack("secid")
    low_px = panel["low"].unstack("secid")
    # Calculate daily range as a percentage of the close price, then smooth and Z-score.
    daily_range_factor = ZSCORE(TS_MEAN((high_px - low_px) / close_px, daily_range_window))

    # --- Factor Combination ---
    # Normalize all factors using ZSCORE to put them on a comparable scale
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_vol_ratio = ZSCORE(vol_ratio_factor)
    normalized_illiq = ZSCORE(illiq_factor)
    normalized_log_value_ratio = ZSCORE(log_value_ratio_factor)
    normalized_overnight_intraday = ZSCORE(overnight_intraday_factor)
    normalized_abnormal_vol = ZSCORE(abnormal_volume_factor)
    normalized_daily_range = ZSCORE(daily_range_factor) # Normalize the new daily range factor

    # Combine the normalized factors with explicit weights and DECAYLINEAR smoothing.
    combined_factor = (
        w_mom_resid * DECAYLINEAR(normalized_mom_resid, decay_mom_resid_window) +
        w_obv_slope * DECAYLINEAR(normalized_obv_slope, decay_obv_slope_window) +
        w_vol_ratio * DECAYLINEAR(normalized_vol_ratio, decay_vol_ratio_window) +
        w_illiq * DECAYLINEAR(normalized_illiq, decay_illiq_window) +
        w_log_value_ratio * DECAYLINEAR(normalized_log_value_ratio, decay_log_value_ratio_window) +
        w_overnight_intraday * DECAYLINEAR(normalized_overnight_intraday, decay_overnight_intraday_window) +
        w_abnormal_vol * DECAYLINEAR(normalized_abnormal_vol, decay_abnormal_vol_window) +
        w_daily_range * DECAYLINEAR(normalized_daily_range, decay_daily_range_window) # Add the new factor with its weight and decay
    )

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)