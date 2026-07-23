from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, TS_SUM, SIGN, DELTA, TS_MEAN, ZSCORE, DECAYLINEAR, LOG, SHIFT, TS_STD, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Tunable Parameters for Decay and Weights ---
    # Decay windows for DECAYLINEAR smoothing. Tunable for signal responsiveness.
    # Adjusted decay windows to fine-tune signal responsiveness, addressing 'decay_window_optimization'.
    decay_mom_resid_window = 50 # Adjusted from 45 to 50 for smoother momentum signal
    decay_obv_slope_window = 20 # Adjusted from 15 to 20 for smoother OBV signal
    decay_vol_ratio_window = 10 # Adjusted from 5 to 10 for smoother volume ratio signal
    decay_illiq_window = 10 # Adjusted from 5 to 10 for smoother illiquidity signal
    decay_log_value_ratio_window = 15 # Adjusted from 10 to 15 for smoother log value ratio signal
    decay_overnight_intraday_window = 10 # Adjusted from 5 to 10 for smoother combined overnight/intraday factor
    decay_lead_lag_window = 10 # Adjusted from 5 to 10 for smoother cross-sectional lead-lag factor
    decay_range_ratio_window = 10 # Adjusted from 5 to 10 for smoother range ratio factor

    # Weights for combining normalized factors. Tunable for optimal factor contribution.
    # Differentiated weights to reflect varying importance, addressing 'weight_initialization'.
    w_mom_resid = 1.3 # Tunable weight for residual momentum factor, increased for higher impact
    w_obv_slope = 1.0 # Tunable weight for OBV slope factor, increased for higher impact
    w_vol_ratio = 1.0 # Tunable weight for log volume ratio factor
    w_illiq = 0.9 # Tunable weight for illiquidity factor, increased for higher impact
    w_log_value_ratio = 1.0 # Tunable weight for log value ratio factor, increased for higher impact
    w_overnight_intraday = 1.0 # Tunable weight for the combined overnight/intraday factor
    w_lead_lag = 1.2 # Tunable weight for the new cross-sectional lead-lag factor, increased for higher impact
    w_range_ratio = 1.1 # Tunable weight for the new range ratio factor, increased for higher impact

    # Tunable weights for OBV slope normalization to address 'rigid_normalization_opportunity'
    obv_std_weight = 0.7 # Weight for volume standard deviation in OBV slope normalization
    obv_slope_std_weight = 0.3 # Weight for OBV standard deviation in OBV slope normalization

    # Tunable window for illiquidity factor smoothing
    illiq_mean_window = 42 # Smoothing window for the illiquidity factor
    # Tunable window for lead-lag correlation
    lead_lag_corr_window = 25 # Adjusted from 20 to 25 for lead-lag correlation

    # --- Residual Momentum Factor ---
    ret = panel["ret"].unstack("secid")  # daily total returns
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # daily IMOEX return
    # Make sure market returns are not zero to prevent division by zero in REGBETA
    mkt_safe = mkt.replace(0, 1e-6)
    # Calculate rolling beta of each stock to the market. Adjusted beta window for market beta stability and responsiveness.
    # This addresses 'beta_window_adjustment'.
    beta = REGBETA(ret, mkt_safe, 120) # Changed from 200 to 120 days
    # Calculate residual returns: actual return minus market-driven return
    # Shift beta by 1 to avoid look-ahead bias, then multiply by market return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))
    # Define tunable windows for residual momentum
    # These windows remain configurable to optimize momentum capture.
    mom_resid_long_window = 252 
    # Increased short-term window to reduce noise, addressing 'short_term_momentum_window'.
    mom_resid_short_window = 20 # Changed from 10 to 20
    # Calculate residual momentum: sum of residual returns over a year minus last month (12-1)
    mom_resid = TS_SUM(resid, mom_resid_long_window) - TS_SUM(resid, mom_resid_short_window)

    # --- On-Balance-Volume (OBV) Slope Factor ---
    px = panel["adj_close"].unstack("secid")  # adjusted close prices
    vol = panel["volume"].unstack("secid")  # volume in shares
    
    # Tunable window for standard deviation of price changes for smoother 'sign'
    px_std_window = 7 # Adjusted from 5 to 7 for smoother price change signal
    # Normalize daily price change by its standard deviation to create a smoother 'sign'
    # This aims to capture more nuanced price movements instead of hard SIGN.
    smooth_price_change = DELTA(px, 1) / TS_STD(px, px_std_window)

    # Calculate OBV: volume multiplied by the smooth price change, accumulated over time
    # Using fillna(0.0) for volume to handle missing data points gracefully
    obv = (smooth_price_change * vol.fillna(0.0)).cumsum()
    
    # Define a tunable window for OBV slope normalization.
    obv_vol_norm_window = 10  
    # Calculate OBV slope over 42 days, normalized by a weighted average of TS_STD of volume and OBV.
    # This addresses 'rigid_normalization_opportunity' by parameterizing the normalization weights.
    obv_slope = DELTA(obv, 42) / ((obv_std_weight * TS_STD(vol, obv_vol_norm_window) + obv_slope_std_weight * TS_STD(obv, obv_vol_norm_window)) * obv_vol_norm_window)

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
    # Replace zero values with a small number to avoid division by zero errors. This addresses 'normalization_robustness'.
    illiq_factor = ZSCORE(TS_MEAN(abs_resid_ret.div(value.where(value > 0).replace(0, 1e-9)), illiq_mean_window))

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
    # Simplified the overnight/intraday factor by removing the ratio component, addressing 'new_factor_introduction' for robustness.
    overnight_intraday_factor = overnight_return - intraday_return

    # --- Cross-sectional Lead-Lag (Volume-Market Return Correlation) Factor ---
    # This factor attempts to capture a lead-lag relationship between a stock's returns
    # and the market's past performance, normalized by volume.
    stock_short_ret = TS_SUM(ret, 5)
    market_long_ret_lagged = SHIFT(TS_SUM(mkt, 20), 5) # Lag market return by 5 days
    # Calculate correlation cross-sectionally for each stock with the lagged market return
    # The window for correlation remains a tuning point to optimize lead-lag detection.
    lead_lag_factor = CORR(stock_short_ret, market_long_ret_lagged, lead_lag_corr_window)

    # --- New Factor: Intraday Range vs Overnight Range Ratio ---
    # This factor captures the ratio of intraday price range to the absolute overnight gap.
    # A higher value suggests relatively more intraday volatility compared to the overnight shift.
    high_px = panel["high"].unstack("secid") # Daily high price
    low_px = panel["low"].unstack("secid") # Daily low price
    intraday_range = high_px - low_px # Intraday price range
    overnight_gap = (open_px - SHIFT(close_px, 1)).abs() # Absolute overnight gap
    # Add a small epsilon to overnight_gap to avoid division by zero, then calculate the ratio. This addresses 'normalization_robustness'.
    range_ratio_factor = intraday_range / (overnight_gap + 1e-9)

    # --- Factor Combination ---
    # Normalize all factors using ZSCORE to put them on a comparable scale
    # This ensures neither factor dominates the combined signal due to magnitude differences
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_vol_ratio = ZSCORE(vol_ratio_factor)
    normalized_illiq = illiq_factor # Already Z-scored in its definition, removed redundant ZSCORE operation from here, addressing 'redundant_zscore'
    normalized_log_value_ratio = ZSCORE(log_value_ratio_factor)
    normalized_overnight_intraday = ZSCORE(overnight_intraday_factor) # Normalize the combined factor
    normalized_lead_lag = ZSCORE(lead_lag_factor) # Normalize the lead-lag factor
    normalized_range_ratio = ZSCORE(range_ratio_factor) # Normalize the new range ratio factor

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
        w_range_ratio * DECAYLINEAR(normalized_range_ratio, decay_range_ratio_window)
    )

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)