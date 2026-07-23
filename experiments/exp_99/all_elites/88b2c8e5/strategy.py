from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, TS_SUM, SIGN, DELTA, TS_MEAN, ZSCORE, DECAYLINEAR, LOG, SHIFT, TS_STD, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Tunable Parameters for Decay and Weights ---
    # Decay windows for DECAYLINEAR smoothing. Tunable for signal responsiveness.
    # Increased decay windows to promote slower, smoother signals, addressing 'decay_window_optimization'.
    decay_mom_resid_window = 40 
    decay_obv_slope_window = 20 
    decay_vol_ratio_window = 10
    decay_illiq_window = 5
    decay_log_value_ratio_window = 5
    decay_overnight_intraday_window = 5 # Decay window for the combined overnight/intraday factor
    decay_lead_lag_window = 5 # Decay window for the new cross-sectional lead-lag factor
    decay_overnight_intraday_ratio_window = 5 # Decay window for the new overnight/intraday ratio factor
    decay_range_ratio_window = 5 # Decay window for the new range ratio factor
    decay_open_to_close_ratio_window = 5 # New tunable decay window for the open_to_close_ratio factor

    # Weights for combining normalized factors. Tunable for optimal factor contribution.
    # Differentiated weights to reflect varying importance, addressing 'weight_initialization'.
    w_mom_resid = 1.2 # Tunable weight for residual momentum factor
    w_obv_slope = 0.9 # Tunable weight for OBV slope factor
    w_vol_ratio = 1.0 # Tunable weight for log volume ratio factor
    w_illiq = 0.8 # Tunable weight for illiquidity factor
    w_log_value_ratio = 0.9 # Tunable weight for log value ratio factor
    w_overnight_intraday = 1.0 # Tunable weight for the combined overnight/intraday factor
    w_lead_lag = 1.1 # Tunable weight for the new cross-sectional lead-lag factor
    w_overnight_intraday_ratio = 1.0 # Tunable weight for the new overnight/intraday ratio factor
    w_range_ratio = 1.0 # Tunable weight for the new range ratio factor
    w_open_to_close_ratio = 1.0 # New tunable weight for the open_to_close_ratio factor

    # Tunable parameters for factor calculation windows
    beta_window = 200 # Tunable window for REGBETA, adjusted to 200 days for stability.
    obv_delta_period = 42 # Tunable period for DELTA in OBV slope calculation, allows for optimization of OBV sensitivity.
    overnight_intraday_diff_weight = 0.7 # Tunable weight for the difference component of overnight/intraday factor
    overnight_intraday_ratio_weight = 0.3 # Tunable weight for the ratio component of overnight/intraday factor

    # --- Residual Momentum Factor ---
    ret = panel["ret"].unstack("secid")  # daily total returns
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # daily IMOEX return
    # Make sure market returns are not zero to prevent division by zero in REGBETA
    mkt_safe = mkt.replace(0, 1e-6)
    # Calculate rolling beta of each stock to the market over `beta_window` days
    beta = REGBETA(ret, mkt_safe, beta_window)
    # Calculate residual returns: actual return minus market-driven return
    # Shift beta by 1 to avoid look-ahead bias, then multiply by market return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))
    # Define tunable windows for residual momentum
    # These windows remain configurable to optimize momentum capture.
    mom_resid_long_window = 252 
    mom_resid_short_window = 10 
    # Calculate residual momentum: sum of residual returns over a year minus last month (12-1)
    mom_resid = TS_SUM(resid, mom_resid_long_window) - TS_SUM(resid, mom_resid_short_window)

    # --- On-Balance-Volume (OBV) Slope Factor ---
    px = panel["adj_close"].unstack("secid")  # adjusted close prices
    vol = panel["volume"].unstack("secid")  # volume in shares
    # Calculate OBV: volume added on up-days, subtracted on down-days.
    # fillna(0.0) handles missing volume, assuming no trade for NaN.
    obv = (SIGN(DELTA(px, 1)) * vol.fillna(0.0)).cumsum()
    # Define a tunable window for OBV slope normalization.
    obv_vol_norm_window = 10  
    # Calculate OBV slope over `obv_delta_period` days, normalized by the standard deviation of OBV over a tunable window.
    # Changed normalization to use TS_STD(obv, ...) for more direct volume signal normalization, addressing 'obv_slope_normalization'.
    obv_slope = DELTA(obv, obv_delta_period) / (obv_vol_norm_window * TS_STD(obv, obv_vol_norm_window))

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
    # Amihud-like illiquidity: absolute residual return divided by value, smoothed over 42 days, then Z-scored.
    # Replace zero values with a small number to avoid division by zero errors.
    illiq_factor = ZSCORE(TS_MEAN(abs_resid_ret.div(value.where(value > 0).replace(0, 1e-9)), 42))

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
    # Weights for the difference and ratio components are now tunable.
    overnight_intraday_diff = overnight_return - intraday_return
    overnight_intraday_ratio_component = (overnight_return + 1) / (intraday_return + 1) - 1
    overnight_intraday_factor = (overnight_intraday_diff_weight * overnight_intraday_diff) + \
                                (overnight_intraday_ratio_weight * overnight_intraday_ratio_component)

    # --- Cross-sectional Lead-Lag (Volume-Market Return Correlation) Factor ---
    # This factor attempts to capture a lead-lag relationship between a stock's returns
    # and the market's past performance, normalized by volume.
    stock_short_ret = TS_SUM(ret, 5)
    market_long_ret_lagged = SHIFT(TS_SUM(mkt, 20), 5) # Lag market return by 5 days
    # Calculate correlation cross-sectionally for each stock with the lagged market return
    # The window for correlation remains a tuning point to optimize lead-lag detection.
    lead_lag_factor = CORR(stock_short_ret, market_long_ret_lagged, 20)

    # --- New Factor: Overnight vs Intraday Return Ratio ---
    # This factor explores the ratio of overnight return to intraday return, capturing relative strength.
    # Adding 1 to returns before division prevents issues with zero/negative returns and allows for a meaningful ratio.
    overnight_intraday_ratio_factor = (overnight_return + 1) / (intraday_return + 1) - 1

    # --- New Factor: Intraday Range vs Overnight Range Ratio ---
    # This factor captures the ratio of intraday price range to the absolute overnight gap.
    # A higher value suggests relatively more intraday volatility compared to the overnight shift.
    high_px = panel["high"].unstack("secid") # Daily high price
    low_px = panel["low"].unstack("secid") # Daily low price
    intraday_range = high_px - low_px # Intraday price range
    overnight_gap = (open_px - SHIFT(close_px, 1)).abs() # Absolute overnight gap
    # Add a small epsilon to overnight_gap to avoid division by zero, then calculate the ratio.
    range_ratio_factor = intraday_range / (overnight_gap + 1e-9)

    # --- New Factor: Open to Close Ratio ---
    # This factor captures the ratio of open to close price, indicating intraday directional movement.
    # A value > 1 suggests price increased during the day, < 1 suggests decrease.
    open_to_close_ratio_factor = open_px / (close_px + 1e-9) # Add small epsilon to avoid division by zero

    # --- Factor Combination ---
    # Normalize all factors using ZSCORE to put them on a comparable scale
    # This ensures neither factor dominates the combined signal due to magnitude differences
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_vol_ratio = ZSCORE(vol_ratio_factor)
    normalized_illiq = illiq_factor # Already Z-scored in its definition
    normalized_log_value_ratio = ZSCORE(log_value_ratio_factor)
    normalized_overnight_intraday = ZSCORE(overnight_intraday_factor) # Normalize the new combined factor
    normalized_lead_lag = ZSCORE(lead_lag_factor) # Normalize the new lead-lag factor
    normalized_overnight_intraday_ratio = ZSCORE(overnight_intraday_ratio_factor) # Normalize the new ratio factor
    normalized_range_ratio = ZSCORE(range_ratio_factor) # Normalize the new range ratio factor
    normalized_open_to_close_ratio = ZSCORE(open_to_close_ratio_factor) # Normalize the new open_to_close_ratio factor

    # Combine the normalized factors with explicit weights and DECAYLINEAR smoothing.
    # Explicit weights allow for tuning the contribution of each factor, improving flexibility.
    combined_factor = (
        w_mom_resid * DECAYLINEAR(normalized_mom_resid, decay_mom_resid_window) +
        w_obv_slope * DECAYLINEAR(normalized_obv_slope, decay_obv_slope_window) +
        w_vol_ratio * DECAYLINEAR(normalized_vol_ratio, decay_vol_ratio_window) +
        w_illiq * DECAYLINEAR(normalized_illiq, decay_illiq_window) +
        w_log_value_ratio * DECAYLINEAR(normalized_log_value_ratio, decay_log_value_ratio_window) +
        w_overnight_intraday * DECAYLINEAR(normalized_overnight_intraday, decay_overnight_intraday_window) +
        w_lead_lag * DECAYLINEAR(normalized_lead_lag, decay_lead_lag_window) +
        w_overnight_intraday_ratio * DECAYLINEAR(normalized_overnight_intraday_ratio, decay_overnight_intraday_ratio_window) +
        w_range_ratio * DECAYLINEAR(normalized_range_ratio, decay_range_ratio_window) +
        w_open_to_close_ratio * DECAYLINEAR(normalized_open_to_close_ratio, decay_open_to_close_ratio_window) # Add the new open to close ratio factor
    )

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)