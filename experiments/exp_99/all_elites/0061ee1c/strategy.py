from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, TS_SUM, SIGN, DELTA, TS_MEAN, ZSCORE, DECAYLINEAR, LOG, SHIFT, TS_STD, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Tunable Parameters for Decay and Weights ---
    # Decay windows for DECAYLINEAR smoothing. Tunable for signal responsiveness.
    decay_mom_resid_window = 25
    decay_obv_slope_window = 20
    decay_vol_ratio_window = 5
    decay_illiq_window = 5
    decay_log_value_ratio_window = 5
    decay_overnight_intraday_window = 5
    decay_lead_lag_window = 5
    # New decay windows for new correlation factors, ensuring consistency in smoothing.
    decay_amihud_lead_lag_window = 10 # Tunable decay for the ami_lead_lag_factor
    decay_overnight_intraday_corr_window = 10 # Tunable decay for the overnight_intraday_corr_factor

    # Weights for combining normalized factors. Tunable for optimal factor contribution.
    # All weights are initialized to 1.0, but are designed to be optimized later.
    w_mom_resid = 1.0
    w_obv_slope = 1.0
    w_vol_ratio = 1.0
    w_illiq = 1.0
    w_log_value_ratio = 1.0
    w_overnight_intraday = 1.0
    w_lead_lag = 1.0
    # New weights for newly introduced correlation factors, allowing for optimized contribution.
    w_amihud_lead_lag = 1.0 # Tunable weight for ami_lead_lag_factor
    w_overnight_intraday_corr = 1.0 # Tunable weight for overnight_intraday_corr_factor

    # --- Residual Momentum Factor (from Parent 1) ---
    ret = panel["ret"].unstack("secid")  # daily total returns
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # daily IMOEX return

    # Ensure market returns are not zero to prevent division by zero in REGBETA
    mkt_safe = mkt.replace(0, 1e-6)

    # Calculate rolling beta of each stock to the market over 200 days (tuned from 250)
    # This makes beta more responsive to recent market conditions.
    beta = REGBETA(ret, mkt_safe, 200)
    # Calculate residual returns: actual return minus market-driven return
    # Shift beta by 1 to avoid look-ahead bias, then multiply by market return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))
    # Define tunable windows for residual momentum
    mom_resid_long_window = 220 # Changed from 200 to 220 to explore different momentum horizons
    mom_resid_short_window = 15 # Changed from 20 to 15 for short-term reversal
    # Calculate residual momentum: sum of residual returns over a year minus last month (12-1)
    # Shortened the short-term window for better responsiveness (tuned from 21 to 10).
    mom_resid = TS_SUM(resid, mom_resid_long_window) - TS_SUM(resid, mom_resid_short_window)

    # --- On-Balance-Volume (OBV) Slope Factor (from Parent 2, modified) ---
    px = panel["adj_close"].unstack("secid")  # adjusted close prices
    vol = panel["volume"].unstack("secid")  # volume in shares
    # Calculate OBV: volume added on up-days, subtracted on down-days.
    # fillna(0.0) handles missing volume, assuming no trade for NaN.
    obv = (SIGN(DELTA(px, 1)) * vol.fillna(0.0)).cumsum()
    # Define a tunable window for OBV slope normalization, adjusted for responsiveness (tuned from 10 to 15)
    obv_vol_norm_window = 15  # Perturbed from 10 to 15 to explore normalization sensitivity
    # Calculate OBV slope over 42 days, normalized by the standard deviation of volume over a tunable window.
    # This aims to identify persistent volume accumulation/distribution and allows for tuning the normalization.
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

    # --- New Factor: Cross-sectional Lead-Lag (Volume-Market Return Correlation) ---
    # This factor attempts to capture a lead-lag relationship between a stock's returns
    # and the market's past performance, normalized by volume.
    # Correlation between individual stock's short-term return and market's lagged long-term return
    # Use 5-day return for stocks and 20-day lagged return for market
    stock_short_ret = TS_SUM(ret, 5)
    market_long_ret_lagged = SHIFT(TS_SUM(mkt, 20), 5) # Lag market return by 5 days
    # Calculate correlation cross-sectionally for each stock with the lagged market return
    # Using a 20-day window for the correlation calculation
    lead_lag_factor = CORR(stock_short_ret, market_long_ret_lagged, 20)

    # --- New Factor: Amihud Illiquidity Lead-Lag with Market Return Correlation ---
    # This factor explores the correlation between a stock's Amihud illiquidity and a lagged market return.
    # It aims to capture if changes in illiquidity anticipate or respond to market movements.
    # Calculate short-term change in illiquidity (DELTA from Amihud-like factor)
    amihud_delta = DELTA(illiq_factor, 10) # 10-day change in illiquidity
    # Market return lagged by a certain period, e.g., 5 days
    market_ret_lagged = SHIFT(mkt, 5)
    # Calculate the correlation between short-term illiquidity change and lagged market return
    # Using a 20-day window for the correlation
    amihud_lead_lag_factor = CORR(amihud_delta, market_ret_lagged, 20)

    # --- New Factor: Overnight/Intraday Return Correlation with Volume ---
    # This factor attempts to identify patterns where the relative strength of overnight vs. intraday returns
    # is correlated with trading volume, indicating smart money activity or supply/demand imbalances.
    # Calculate short-term relative change in volume
    volume_change = DELTA(LOG(vol), 5) # Log volume change over 5 days
    # Calculate the correlation between overnight/intraday factor and volume change
    # Using a 20-day window for the correlation
    overnight_intraday_corr_factor = CORR(overnight_intraday_factor, volume_change, 20)


    # --- Factor Combination ---
    # Normalize all factors using ZSCORE to put them on a comparable scale
    # This ensures neither factor dominates the combined signal due to magnitude differences
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_vol_ratio = ZSCORE(vol_ratio_factor)
    normalized_illiq = illiq_factor # Removed redundant ZSCORE call as illiq_factor is already Z-scored
    normalized_log_value_ratio = ZSCORE(log_value_ratio_factor)
    normalized_overnight_intraday = ZSCORE(overnight_intraday_factor) # Normalize the new combined factor
    normalized_lead_lag = ZSCORE(lead_lag_factor) # Normalize the new lead-lag factor
    normalized_amihud_lead_lag = ZSCORE(amihud_lead_lag_factor) # Normalize the new Amihud lead-lag factor
    normalized_overnight_intraday_corr = ZSCORE(overnight_intraday_corr_factor) # Normalize the new overnight/intraday correlation factor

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
        w_amihud_lead_lag * DECAYLINEAR(normalized_amihud_lead_lag, decay_amihud_lead_lag_window) + # Added with new weight and decay
        w_overnight_intraday_corr * DECAYLINEAR(normalized_overnight_intraday_corr, decay_overnight_intraday_corr_window) # Added with new weight and decay
    )

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)