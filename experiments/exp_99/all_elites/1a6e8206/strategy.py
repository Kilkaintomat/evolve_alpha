from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, TS_SUM, SIGN, DELTA, TS_MEAN, ZSCORE, DECAYLINEAR, LOG, SHIFT, TS_STD, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Tunable Parameters for Decay and Weights ---
    # Decay windows for DECAYLINEAR smoothing. Tunable for signal responsiveness.
    # Converted to tuples for external hyperparameter tuning, accessing the first element for current execution.
    decay_mom_resid_window = (35, 65) # Tunable range for momentum decay window, allowing tuning of responsiveness
    decay_obv_slope_window = (10, 25) # Tunable range for OBV slope decay window, allowing tuning of responsiveness
    decay_vol_ratio_window = (5, 15) # Tunable range for volume ratio decay window, allowing tuning of responsiveness
    decay_illiq_window = (5, 12) # Tunable range for illiquidity decay window, allowing tuning of responsiveness
    decay_log_value_ratio_window = (8, 20) # Tunable range for log value ratio decay window, allowing tuning of responsiveness
    decay_overnight_intraday_window = (3, 10) # Tunable range for combined overnight/intraday factor decay
    decay_lead_lag_window = (3, 10) # Tunable range for cross-sectional lead-lag factor decay
    decay_range_ratio_window = (3, 10) # Tunable range for range ratio factor decay

    # Weights for combining normalized factors. Tunable for optimal factor contribution.
    # Converted to tuples for external hyperparameter tuning, accessing the first element for current execution.
    w_mom_resid = (1.3, 1.6) # Tunable range for residual momentum factor weight
    w_obv_slope = (0.9, 1.2) # Tunable range for OBV slope factor weight
    w_vol_ratio = (1.0, 1.3) # Tunable range for log volume ratio factor weight
    w_illiq = (0.8, 1.1) # Tunable range for illiquidity factor weight
    w_log_value_ratio = (0.9, 1.2) # Tunable range for log value ratio factor weight
    w_overnight_intraday = (1.0, 1.3) # Tunable range for overnight/intraday factor weight
    w_lead_lag = (1.1, 1.4) # Tunable range for cross-sectional lead-lag factor weight
    w_range_ratio = (1.0, 1.3) # Tunable range for range ratio factor weight

    # Tunable weights for OBV slope normalization. Now defined as ranges for optimization.
    obv_std_weight = (0.7, 0.9) # Tunable range for volume standard deviation weight in OBV slope normalization
    obv_slope_std_weight = (0.3, 0.5) # Tunable range for OBV standard deviation weight in OBV slope normalization

    # Tunable window for illiquidity factor smoothing. Now defined as a range for optimization.
    illiq_mean_window = (30, 60) # Tunable range for illiquidity factor smoothing window
    # Tunable window for lead-lag correlation
    lead_lag_corr_window = (15, 30) # Tunable range to explore different lead-lag relationships

    # --- Residual Momentum Factor ---
    ret = panel["ret"].unstack("secid")  # daily total returns
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # daily IMOEX return
    # Make sure market returns are not zero to prevent division by zero in REGBETA
    mkt_safe = mkt.replace(0, 1e-6)
    # Calculate rolling beta of each stock to the market. Adjusted beta window for market beta stability and responsiveness.
    beta = REGBETA(ret, mkt_safe, 120)
    # Calculate residual returns: actual return minus market-driven return
    # Shift beta by 1 to avoid look-ahead bias, then multiply by market return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))
    # Define tunable windows for residual momentum. Converted to tuples for external tuning.
    mom_resid_long_window = (252, 252) # Standard long-term momentum window (1 year), kept fixed
    mom_resid_short_window = (20, 40) # Tunable range for short-term window for residual momentum, captures recent performance
    # Calculate residual momentum: sum of residual returns over a year minus last month (12-1)
    mom_resid = TS_SUM(resid, mom_resid_long_window[0]) - TS_SUM(resid, mom_resid_short_window[0])

    # --- On-Balance-Volume (OBV) Slope Factor ---
    px = panel["adj_close"].unstack("secid")  # adjusted close prices
    vol = panel["volume"].unstack("secid")  # volume in shares
    
    # Calculate OBV using the SIGN of price changes, as this proved more effective than smoothed changes.
    # Using fillna(0.0) for volume to handle missing data points gracefully.
    obv = (SIGN(DELTA(px, 1)) * vol.fillna(0.0)).cumsum()
    
    # Define a tunable window for OBV slope normalization.
    obv_vol_norm_window = 10  
    # Calculate OBV slope over 42 days, normalized by a weighted average of TS_STD of volume and OBV.
    # The weights obv_std_weight and obv_slope_std_weight are now tunable ranges, accessing the first element for initial execution.
    obv_slope = DELTA(obv, 42) / ((obv_std_weight[0] * TS_STD(vol, obv_vol_norm_window) + obv_slope_std_weight[0] * TS_STD(obv, obv_vol_norm_window)) * obv_vol_norm_window)

    # --- Log Volume Ratio Factor ---
    # This factor aims to capture changes in liquidity or investor interest by comparing
    # short-term cumulative volume to long-term cumulative volume, using logarithmic scaling
    # to handle potential skewness in volume data.
    # Parameterized short and long windows for future tuning.
    vol_ratio_short_window = 21 # Tunable short window for log volume ratio
    vol_ratio_long_window = 63  # Tunable long window for log volume ratio
    log_vol_short = LOG(TS_SUM(vol, vol_ratio_short_window)) # Log of short-term cumulative volume
    log_vol_long = LOG(TS_SUM(vol, vol_ratio_long_window))  # Log of long-term cumulative volume
    vol_ratio_factor = log_vol_short / log_vol_long # Ratio of short-term to long-term log volume

    # --- Residual Illiquidity (Amihud-like) Factor ---
    # This factor aims to capture idiosyncratic illiquidity, leveraging residual returns
    # and normalizing by trading value. High values indicate higher illiquidity.
    value = panel["value"].unstack("secid")  # daily turnover in rubles
    # Calculate absolute residual returns for illiquidity measure
    abs_resid_ret = resid.abs()
    # Amihud-like illiquidity: absolute residual return divided by value, smoothed over illiq_mean_window days, then Z-scored.
    # Replace zero values with a small number to avoid division by zero errors.
    # illiq_mean_window is now a tunable range, accessing the first element for initial execution.
    illiq_factor = ZSCORE(TS_MEAN(abs_resid_ret.div(value.where(value > 0).replace(0, 1e-9)), illiq_mean_window[0]))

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
    # Access the first element of the range for lead_lag_corr_window
    lead_lag_factor = CORR(stock_short_ret, market_long_ret_lagged, lead_lag_corr_window[0])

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
    normalized_overnight_intraday = ZSCORE(overnight_intraday_factor)
    normalized_lead_lag = ZSCORE(lead_lag_factor)
    normalized_range_ratio = ZSCORE(range_ratio_factor)

    # Combine the normalized factors with explicit weights and DECAYLINEAR smoothing.
    # The weights and decay windows are now taken from the first element of their respective ranges for initial execution.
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