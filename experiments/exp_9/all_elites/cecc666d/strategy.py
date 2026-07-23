from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, TS_SUM, SIGN, DELTA, TS_MEAN, ZSCORE, DECAYLINEAR, LOG, SHIFT, TS_STD, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Tunable Parameters for Decay and Weights ---
    # Decay windows for DECAYLINEAR smoothing. Tunable for signal responsiveness.
    decay_mom_resid_window = 20 # Decay window for residual momentum, reverted to 20 based on parent 1's fitness.
    decay_obv_slope_window = 10 # Decay window for OBV slope, reverted to 10 based on parent 1's fitness.
    decay_vol_ratio_window = 5 # Decay window for log volume ratio.
    decay_illiq_window = 5 # Decay window for illiquidity factor.
    decay_log_value_ratio_window = 5 # Decay window for log value ratio factor.
    decay_overnight_intraday_window = 5 # Decay window for the combined overnight/intraday factor.
    decay_lead_lag_window = 5 # Decay window for the new cross-sectional lead-lag factor.
    decay_overnight_intraday_ratio_window = 5 # Decay window for the new overnight/intraday ratio factor.
    decay_range_ratio_window = 5 # Decay window for the new range ratio factor.
    decay_intraday_reversal_window = 5 # Decay window for the new intraday reversal factor.

    # Weights for combining normalized factors. Tunable for optimal factor contribution.
    # All weights are initialized to 1.0, addressing the 'weight_initialization' insight.
    w_mom_resid = 1.0 # Tunable weight for residual momentum factor.
    w_obv_slope = 1.0 # Tunable weight for OBV slope factor.
    w_vol_ratio = 1.0 # Tunable weight for log volume ratio factor.
    w_illiq = 1.0 # Tunable weight for illiquidity factor.
    w_log_value_ratio = 1.0 # Tunable weight for log value ratio factor.
    w_overnight_intraday = 1.0 # Tunable weight for the combined overnight/intraday factor.
    w_lead_lag = 1.0 # Tunable weight for the new cross-sectional lead-lag factor.
    w_overnight_intraday_ratio = 1.0 # Tunable weight for the new overnight/intraday ratio factor.
    w_range_ratio = 1.0 # Tunable weight for the new range ratio factor.
    w_intraday_reversal = 1.0 # Tunable weight for the new intraday reversal factor.

    # --- Residual Momentum Factor ---
    ret = panel["ret"].unstack("secid")  # daily total returns
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # daily IMOEX return
    # Calculate rolling beta of each stock to the market over 200 days.
    beta = REGBETA(ret, mkt, 200)
    # Calculate residual returns: actual return minus market-driven return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))
    # Reverted momentum windows to 252 and 10 days, based on Parent 1's higher fitness.
    mom_resid_long_window = 252 # Long window for residual momentum.
    mom_resid_short_window = 10 # Short window for residual momentum.
    # Calculate residual momentum: sum of residual returns over a year minus last month.
    mom_resid = TS_SUM(resid, mom_resid_long_window) - TS_SUM(resid, mom_resid_short_window)

    # --- On-Balance-Volume (OBV) Slope Factor ---
    px = panel["adj_close"].unstack("secid")  # adjusted close prices
    vol = panel["volume"].unstack("secid")  # volume in shares
    # Calculate OBV: volume added on up-days, subtracted on down-days.
    obv = (SIGN(DELTA(px, 1)) * vol.fillna(0.0)).cumsum()
    # Define a tunable window for OBV slope normalization.
    obv_vol_norm_window = 10  # Reverted to 10 for responsiveness.
    # Calculate OBV slope over 42 days, normalized by the standard deviation of volume.
    obv_slope = DELTA(obv, 42) / (obv_vol_norm_window * TS_STD(vol, obv_vol_norm_window))

    # --- Log Volume Ratio Factor ---
    # Compares short-term to long-term cumulative volume, log-scaled.
    vol_ratio_short_window = 21 # Short window for volume ratio.
    vol_ratio_long_window = 63  # Long window for volume ratio.
    log_vol_short = LOG(TS_SUM(vol, vol_ratio_short_window)) # Log of short-term cumulative volume.
    log_vol_long = LOG(TS_SUM(vol, vol_ratio_long_window))  # Log of long-term cumulative volume.
    vol_ratio_factor = log_vol_short / log_vol_long # Ratio of short-term to long-term log volume.

    # --- Residual Illiquidity (Amihud-like) Factor ---
    # Captures idiosyncratic illiquidity using residual returns and trading value.
    value = panel["value"].unstack("secid")  # daily turnover in rubles
    abs_resid_ret = resid.abs() # Absolute residual returns.
    # Amihud-like illiquidity, smoothed and Z-scored.
    illiq_factor = ZSCORE(TS_MEAN(abs_resid_ret.div(value.where(value > 0).replace(0, 1e-9)), 42))

    # --- Log Value Ratio Factor ---
    # Similar to vol_ratio but uses 'value' (turnover).
    log_value_short = LOG(TS_SUM(value, 20)) # Log of 20-day cumulative value.
    log_value_long = LOG(TS_SUM(value, 60)) # Log of 60-day cumulative value.
    log_value_ratio_factor = log_value_short / log_value_long # Ratio of short-term to long-term log value.

    # --- Overnight vs Intraday Return Difference Factor ---
    # Difference between overnight return and intraday return.
    open_px = panel["open"].unstack("secid") # Daily open price.
    close_px = panel["close"].unstack("secid") # Daily close price.
    overnight_return = (open_px - SHIFT(close_px, 1)) / SHIFT(close_px, 1) # Overnight return.
    intraday_return = (close_px - open_px) / open_px # Intraday return.
    overnight_intraday_factor = overnight_return - intraday_return # Combined overnight/intraday.

    # --- Cross-sectional Lead-Lag (Volume-Market Return Correlation) Factor ---
    # Correlation between stock's short-term returns and lagged market returns.
    stock_short_ret = TS_SUM(ret, 5)
    market_long_ret_lagged = SHIFT(TS_SUM(mkt, 20), 5) # Lagged market return.
    lead_lag_factor = CORR(stock_short_ret, market_long_ret_lagged, 20) # Cross-sectional correlation.

    # --- New Factor: Overnight vs Intraday Return Ratio ---
    # Ratio of overnight return to intraday return.
    overnight_intraday_ratio_factor = (overnight_return + 1) / (intraday_return + 1) - 1

    # --- New Factor: Intraday Range vs Overnight Range Ratio ---
    # Ratio of intraday price range to the absolute overnight gap.
    high_px = panel["high"].unstack("secid") # Daily high price.
    low_px = panel["low"].unstack("secid") # Daily low price.
    intraday_range = high_px - low_px # Intraday price range.
    overnight_gap = (open_px - SHIFT(close_px, 1)).abs() # Absolute overnight gap.
    range_ratio_factor = intraday_range / (overnight_gap + 1e-9) # Ratio, with epsilon for stability.

    # --- New Factor: Intraday Reversal Factor ---
    # Captures short-term reversal within the day, normalized by volatility.
    # Calculate intraday range as a percentage change from previous close.
    intraday_range_change = (high_px - low_px) / SHIFT(close_px, 1) - 1
    # Calculate absolute change for volatility normalization.
    daily_range_abs_change = ((high_px - low_px) / SHIFT(close_px, 1) - 1).abs()
    # Normalize the intraday range change by its trailing standard deviation.
    intraday_reversal_factor = intraday_range_change / (TS_STD(daily_range_abs_change, 20) + 1e-9)

    # --- Factor Combination ---
    # Normalize all factors using ZSCORE to put them on a comparable scale.
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_vol_ratio = ZSCORE(vol_ratio_factor)
    normalized_illiq = illiq_factor # Already Z-scored.
    normalized_log_value_ratio = ZSCORE(log_value_ratio_factor)
    normalized_overnight_intraday = ZSCORE(overnight_intraday_factor) # Normalize the new combined factor.
    normalized_lead_lag = ZSCORE(lead_lag_factor) # Normalize the new lead-lag factor.
    normalized_overnight_intraday_ratio = ZSCORE(overnight_intraday_ratio_factor) # Normalize the new ratio factor.
    normalized_range_ratio = ZSCORE(range_ratio_factor) # Normalize the new range ratio factor.
    normalized_intraday_reversal = ZSCORE(intraday_reversal_factor) # Normalize the new intraday reversal factor.

    # Combine the normalized factors with explicit weights and DECAYLINEAR smoothing.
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
        w_intraday_reversal * DECAYLINEAR(normalized_intraday_reversal, decay_intraday_reversal_window)
    )

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)