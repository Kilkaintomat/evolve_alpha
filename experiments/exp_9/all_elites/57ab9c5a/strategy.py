from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, TS_SUM, SIGN, DELTA, TS_MEAN, ZSCORE, DECAYLINEAR, LOG, SHIFT, TS_STD, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Tunable Parameters for Decay and Weights ---
    # Decay windows for DECAYLINEAR smoothing. Tunable for signal responsiveness.
    decay_mom_resid_window = (30, 50) # Adjusted from 40 for wider exploration based on beneficial decay_window_tuning insight
    decay_obv_slope_window = (10, 20) # Adjusted from 15 for wider exploration based on beneficial decay_window_tuning insight
    decay_vol_ratio_window = (3, 7) # Adjusted from 5 for wider exploration based on beneficial decay_window_tuning insight
    decay_illiq_window = (6, 10) # Adjusted from 8 for wider exploration
    decay_log_value_ratio_window = (8, 12) # Adjusted from 10 for wider exploration
    decay_overnight_intraday_window = (3, 7) # Adjusted from 5 for wider exploration
    decay_lead_lag_window = (3, 7) # Adjusted from 5 for wider exploration
    decay_range_ratio_window = (3, 7) # Adjusted from 5 for wider exploration

    # Weights for combining normalized factors. Tunable for optimal factor contribution.
    w_mom_resid = (1.0, 1.4) # Adjusted from 1.2 for wider exploration based on beneficial factor_weight_tuning insight
    w_obv_slope = (0.7, 1.1) # Adjusted from 0.9 for wider exploration based on beneficial factor_weight_tuning insight
    w_vol_ratio = (0.8, 1.2) # Adjusted from 1.0 for wider exploration
    w_illiq = (0.6, 1.0) # Adjusted from 0.8 for wider exploration
    w_log_value_ratio = (0.7, 1.1) # Adjusted from 0.9 for wider exploration
    w_overnight_intraday = (0.8, 1.2) # Adjusted from 1.0 for wider exploration
    w_lead_lag = (0.9, 1.3) # Adjusted from 1.1 for wider exploration
    w_range_ratio = (0.8, 1.2) # Adjusted from 1.0 for wider exploration

    # Tunable weights for OBV slope normalization
    obv_std_weight = (0.6, 0.8) # Adjusted from 0.7 for wider exploration
    obv_slope_std_weight = (0.2, 0.4) # Adjusted from 0.3 for wider exploration

    # Tunable window for illiquidity factor smoothing. Parameterized for future tuning.
    illiq_mean_window = (30, 50) # Turned into a tunable parameter from fixed 42 based on rigid illiquidity_mean_window insight
    # Tunable window for lead-lag correlation
    lead_lag_corr_window = (20, 30) # Turned into a tunable parameter from fixed 25 based on rigid parameter_tuning insight
    # Tunable beta window for REGBETA calculation
    beta_window = (100, 140) # Turned into a tunable parameter from fixed 120 based on rigid parameter_tuning insight

    # --- Residual Momentum Factor ---
    ret = panel["ret"].unstack("secid") # daily total returns
    mkt = panel["mkt_ret"].groupby(level="begin").first() # daily IMOEX return
    # Make sure market returns are not zero to prevent division by zero in REGBETA
    mkt_safe = mkt.replace(0, 1e-6)
    # Calculate rolling beta of each stock to the market. Adjusted beta window for market beta stability and responsiveness.
    beta = REGBETA(ret, mkt_safe, beta_window[0]) # Use the first element of the tuple for the current run
    # Calculate residual returns: actual return minus market-driven return
    # Shift beta by 1 to avoid look-ahead bias, then multiply by market return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))
    # Define tunable windows for residual momentum
    mom_resid_long_window = 252 # Kept fixed for now as per current beneficial insights
    # Increased short-term window to reduce noise.
    mom_resid_short_window = 20 # Kept fixed for now as per current beneficial insights
    # Calculate residual momentum: sum of residual returns over a year minus last month (12-1)
    mom_resid = TS_SUM(resid, mom_resid_long_window) - TS_SUM(resid, mom_resid_short_window)

    # --- On-Balance-Volume (OBV) Slope Factor ---
    px = panel["adj_close"].unstack("secid") # adjusted close prices
    vol = panel["volume"].unstack("secid") # volume in shares
    
    # Calculate OBV using the SIGN of price changes, as this proved more effective than smoothed changes.
    # Using fillna(0.0) for volume to handle missing data points gracefully.
    obv = (SIGN(DELTA(px, 1)) * vol.fillna(0.0)).cumsum()
    
    # Define a tunable window for OBV slope normalization.
    obv_vol_norm_window = 10 # Kept fixed for now as per current beneficial insights
    # Calculate OBV slope over 42 days, normalized by a weighted average of TS_STD of volume and OBV.
    obv_slope = DELTA(obv, 42) / ((obv_std_weight[0] * TS_STD(vol, obv_vol_norm_window) + obv_slope_std_weight[0] * TS_STD(obv, obv_vol_norm_window)) * obv_vol_norm_window)

    # --- Log Volume Ratio Factor ---
    # This factor aims to capture changes in liquidity or investor interest by comparing
    # short-term cumulative volume to long-term cumulative volume, using logarithmic scaling
    # to handle potential skewness in volume data.
    # Parameterized short and long windows for future tuning.
    vol_ratio_short_window = 21 # Tunable short window for log volume ratio
    vol_ratio_long_window = 63 # Tunable long window for log volume ratio
    log_vol_short = LOG(TS_SUM(vol, vol_ratio_short_window)) # Log of short-term cumulative volume
    log_vol_long = LOG(TS_SUM(vol, vol_ratio_long_window)) # Log of long-term cumulative volume
    vol_ratio_factor = log_vol_short / log_vol_long # Ratio of short-term to long-term log volume

    # --- Residual Illiquidity (Amihud-like) Factor ---
    # This factor aims to capture idiosyncratic illiquidity, leveraging residual returns
    # and normalizing by trading value. High values indicate higher illiquidity.
    value = panel["value"].unstack("secid") # daily turnover in rubles
    # Calculate absolute residual returns for illiquidity measure
    abs_resid_ret = resid.abs()
    # Amihud-like illiquidity: absolute residual return divided by value, smoothed over illiq_mean_window days, then Z-scored.
    # Replace zero values with a small number to avoid division by zero errors.
    illiq_factor = ZSCORE(TS_MEAN(abs_resid_ret.div(value.where(value > 0).replace(0, 1e-9)), illiq_mean_window[0])) # Use the first element of the tuple for the current run

    # --- Log Value Ratio Factor ---
    # This factor is similar to vol_ratio but uses 'value' (turnover) instead of 'volume' (shares).
    # It provides an alternative measure of liquidity based on monetary flow, capturing changes
    # in short-term vs. long-term cumulative value.
    log_value_short = LOG(TS_SUM(value, 20)) # Log of 20-day cumulative value
    log_value_long = LOG(TS_SUM(value, 60)) # Log of 60-day cumulative value
    log_value_ratio_factor = log_value_short / log_value_long # Ratio of short-term to long-term log value

    # --- Overnight vs Intraday Return Difference Factor ---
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

    # --- Cross-sectional Lead-Lag (Volume-Market Return Correlation) Factor ---
    # This factor attempts to capture a lead-lag relationship between a stock's returns
    # and the market's past performance, normalized by volume.
    stock_short_ret = TS_SUM(ret, 5)
    market_long_ret_lagged = SHIFT(TS_SUM(mkt, 20), 5) # Lag market return by 5 days
    # Calculate correlation cross-sectionally for each stock with the lagged market return
    lead_lag_factor = CORR(stock_short_ret, market_long_ret_lagged, lead_lag_corr_window[0]) # Use the first element of the tuple for the current run

    # --- New Factor: Intraday Range vs Overnight Range Ratio ---
    # This factor captures the ratio of intraday price range to the absolute overnight gap.
    # A higher value suggests relatively more intraday volatility compared to the overnight shift.
    high_px = panel["high"].unstack("secid") # Daily high price
    low_px = panel["low"].unstack("secid") # Daily low price
    intraday_range = high_px - low_px # Intraday price range
    overnight_gap = (open_px - SHIFT(close_px, 1)).abs() # Absolute overnight gap
    # Add a small epsilon to overnight_gap to avoid division by zero, then calculate the ratio.
    range_ratio_factor = intraday_range / (overnight_gap + 1e-9)

    # --- Factor Combination ---
    # Normalize all factors using ZSCORE to put them on a comparable scale
    # This ensures neither factor dominates the combined signal due to magnitude differences
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_vol_ratio = ZSCORE(vol_ratio_factor)
    normalized_illiq = illiq_factor # Already Z-scored in its definition, no redundant ZSCORE operation.
    normalized_log_value_ratio = ZSCORE(log_value_ratio_factor)
    normalized_overnight_intraday = ZSCORE(overnight_intraday_factor) # Normalize the combined factor
    normalized_lead_lag = ZSCORE(lead_lag_factor) # Normalize the lead-lag factor
    normalized_range_ratio = ZSCORE(range_ratio_factor) # Normalize the new range ratio factor

    # Combine the normalized factors with explicit weights and DECAYLINEAR smoothing.
    # Explicit weights allow for tuning the contribution of each factor, improving flexibility.
    combined_factor = (
        w_mom_resid[0] * DECAYLINEAR(normalized_mom_resid, decay_mom_resid_window[0]) +
        w_obv_slope[0] * DECAYLINEAR(normalized_obv_slope, decay_obv_slope_window[0]) +
        w_vol_ratio[0] * DECAYLINEAR(normalized_vol_ratio, decay_vol_ratio_window[0]) +
        w_illiq[0] * DECAYLINEAR(normalized_illiq, decay_illiq_window[0]) +
        w_log_value_ratio[0] * DECAYLINEAR(normalized_log_value_ratio, decay_log_value_ratio_window[0]) +
        w_overnight_intraday[0] * DECAYLINEAR(normalized_overnight_intraday, decay_overnight_intraday_window[0]) +
        w_lead_lag[0] * DECAYLINEAR(normalized_lead_lag, decay_lead_lag_window[0]) +
        w_range_ratio[0] * DECAYLINEAR(normalized_range_ratio, decay_range_ratio_window[0])
    )

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)