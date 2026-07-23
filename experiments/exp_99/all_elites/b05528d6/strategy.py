from __future__ import annotations

import pandas as pd

from helper import RANK, DELTA, TS_MEAN, TS_STD, SHIFT, ZSCORE, DECAYLINEAR, REGBETA, SIGN, LOG, TS_SUM, CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Tunable Parameters for Decay and Weights ---
    # Decay windows for DECAYLINEAR smoothing. Tunable for signal responsiveness.
    decay_obv_slope_window = 15  # Adjusted from 10 to 15 for potentially smoother OBV signal
    decay_overnight_window = 5  # Decay window for the new overnight/intraday factor, tunable for its contribution.

    # Decay windows for factors reintroduced from Parent 1
    decay_mom_resid_window = 40  # Decay window for residual momentum.
    decay_vol_ratio_window = 10  # Decay window for log volume ratio.
    decay_illiq_window = 5  # Decay window for illiquidity factor.
    decay_log_value_ratio_window = 5  # Decay window for log value ratio.
    decay_lead_lag_window = 10  # Decay window for cross-sectional lead-lag factor.
    decay_intraday_vol_window = 5 # New decay window for intraday volatility factor.

    # Weights for combining normalized factors. Tunable for optimal factor contribution.
    # Introduced explicit weights for each factor to allow for better tuning and to address the 'rigid' insight.
    w_obv_slope = 0.9  # Tunable weight for OBV slope factor.
    w_overnight_intraday = 1.0  # Tunable weight for the combined overnight/intraday factor.

    # Weights for factors reintroduced from Parent 1
    w_mom_resid = 1.3  # Tunable weight for residual momentum factor.
    w_vol_ratio = 1.0  # Tunable weight for log volume ratio factor.
    w_illiq = 0.8  # Tunable weight for illiquidity factor.
    w_log_value_ratio = 0.9  # Tunable weight for log value ratio factor.
    w_lead_lag = 1.1  # Tunable weight for the new cross-sectional lead-lag factor.
    w_intraday_vol = 0.8 # Tunable weight for the new intraday volatility factor.

    # --- Tunable Window Parameters for Factors ---
    obv_window = 21  # Window for OBV slope calculation. Previously fixed at 21.
    vol_norm_window = 63  # Window for mean volume normalization. Previously fixed at 63.
    px_std_window = 5  # px_std_window made tunable to optimize the smoothing of price changes.

    # Window parameters for factors reintroduced from Parent 1
    beta_window = 120  # Tunable window for market beta calculation.
    mom_resid_long_window = 252  # Long window for residual momentum.
    mom_resid_short_window = 10  # Short window for residual momentum.
    vol_ratio_short_window = 21  # Tunable short window for log volume ratio.
    vol_ratio_long_window = 63  # Tunable long window for log volume ratio.
    illiq_mean_window = 42  # Tunable window for illiquidity factor smoothing.
    log_value_short_window = 20  # Tunable short window for log value ratio.
    log_value_long_window = 60  # Tunable long window for log value ratio.
    lead_lag_corr_window = 20  # Tunable correlation window for lead_lag_factor.
    intraday_vol_window = 5 # Tunable window for smoothing the intraday volatility factor.

    # Panel data extraction
    px = panel["adj_close"].unstack("secid")  # Adjusted close prices
    vol = panel["volume"].unstack("secid")  # Volume in shares
    open_px = panel["open"].unstack("secid")  # Daily open price
    close_px = panel["close"].unstack("secid")  # Daily close price
    ret = panel["ret"].unstack("secid")  # daily total returns
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # daily IMOEX return
    value = panel["value"].unstack("secid")  # daily turnover in rubles
    high_px = panel["high"].unstack("secid") # Daily high price
    low_px = panel["low"].unstack("secid") # Daily low price

    # --- OBV Slope Factor ---
    # Normalize daily price change by its standard deviation to create a smoother 'sign'
    # This replaces the hard `SIGN` function to capture more nuanced price movements.
    # px_std_window is now tunable for optimization.
    smooth_price_change = DELTA(px, 1) / TS_STD(px, px_std_window)

    # Calculate OBV: volume multiplied by the smooth price change, accumulated over time
    # Using fillna(0.0) for volume to handle missing data points gracefully
    obv = (smooth_price_change * vol.fillna(0.0)).cumsum()

    # Calculate the slope of OBV over a tunable window
    # Normalized by the mean volume over another tunable window to make it cross-sectionally comparable
    obv_slope_factor = DELTA(obv, obv_window) / (obv_window * TS_MEAN(vol, vol_norm_window))

    # --- Overnight vs Intraday Return Difference Factor ---
    # This factor captures the difference between overnight return and intraday return.
    # A positive value means overnight returns were stronger than intraday returns for that day.
    overnight_return = (open_px - SHIFT(close_px, 1)) / SHIFT(close_px, 1)
    intraday_return = (close_px - open_px) / open_px
    overnight_intraday_factor = overnight_return - intraday_return

    # --- Residual Momentum Factor (Reintroduced) ---
    # Calculate rolling beta of each stock to the market over `beta_window` days.
    beta = REGBETA(ret, mkt, beta_window)
    # Calculate residual returns: actual return minus market-driven return
    # Shift beta by 1 to avoid look-ahead bias, then multiply by market return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))
    # Calculate residual momentum: sum of residual returns over a long window minus a short window
    mom_resid = TS_SUM(resid, mom_resid_long_window) - TS_SUM(resid, mom_resid_short_window)

    # --- Log Volume Ratio Factor (Reintroduced) ---
    # This factor aims to capture changes in liquidity or investor interest.
    log_vol_short = LOG(TS_SUM(vol, vol_ratio_short_window))  # Log of short-term cumulative volume
    log_vol_long = LOG(TS_SUM(vol, vol_ratio_long_window))  # Log of long-term cumulative volume
    vol_ratio_factor = log_vol_short / log_vol_long  # Ratio of short-term to long-term log volume

    # --- Residual Illiquidity (Amihud-like) Factor (Reintroduced) ---
    # This factor aims to capture idiosyncratic illiquidity.
    abs_resid_ret = resid.abs()
    # Amihud-like illiquidity: absolute residual return divided by value, smoothed over `illiq_mean_window` days, then Z-scored.
    # Replace zero values with a small number to avoid division by zero errors.
    illiq_factor = ZSCORE(TS_MEAN(abs_resid_ret.div(value.where(value > 0).replace(0, 1e-9)), illiq_mean_window))

    # --- Log Value Ratio Factor (Reintroduced) ---
    # This factor provides an alternative measure of liquidity based on monetary flow.
    log_value_short = LOG(TS_SUM(value, log_value_short_window))  # Log of tunable short-term cumulative value
    log_value_long = LOG(TS_SUM(value, log_value_long_window))  # Log of tunable long-term cumulative value
    log_value_ratio_factor = log_value_short / log_value_long  # Ratio of short-term to long-term log value

    # --- Cross-sectional Lead-Lag (Volume-Market Return Correlation) Factor (Reintroduced) ---
    # This factor attempts to capture a lead-lag relationship between a stock's returns
    # and the market's past performance.
    stock_short_ret = TS_SUM(ret, 5)
    market_long_ret_lagged = SHIFT(TS_SUM(mkt, 20), 5)  # Lag market return by 5 days
    # Calculate correlation cross-sectionally for each stock with the lagged market return using a tunable window.
    lead_lag_factor = CORR(stock_short_ret, market_long_ret_lagged, lead_lag_corr_window)
    
    # --- New Factor: Intraday Volatility Ratio ---
    # This factor measures the intraday price range relative to the previous close.
    # It aims to capture daily volatility normalized by price level.
    intraday_range = high_px - low_px # Calculate the daily intraday range
    # Normalize by the previous close price to get a ratio, avoiding division by zero if close_px is 0.
    # Use a small epsilon to handle potential division by zero for robustness.
    intraday_volatility_factor = TS_MEAN(intraday_range / (SHIFT(close_px, 1) + 1e-9), intraday_vol_window)

    # --- Factor Combination ---
    # Normalize all factors using ZSCORE to put them on a comparable scale.
    normalized_obv_slope = ZSCORE(obv_slope_factor)
    normalized_overnight_intraday = ZSCORE(overnight_intraday_factor)
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_vol_ratio = ZSCORE(vol_ratio_factor)
    normalized_illiq = illiq_factor  # Already Z-scored in its definition
    normalized_log_value_ratio = ZSCORE(log_value_ratio_factor)
    normalized_lead_lag = ZSCORE(lead_lag_factor)
    normalized_intraday_volatility = ZSCORE(intraday_volatility_factor) # Normalize the new intraday volatility factor.

    # Combine the normalized factors with explicit weights and DECAYLINEAR smoothing.
    combined_factor = (
        w_obv_slope * DECAYLINEAR(normalized_obv_slope, decay_obv_slope_window) +
        w_overnight_intraday * DECAYLINEAR(normalized_overnight_intraday, decay_overnight_window) +
        w_mom_resid * DECAYLINEAR(normalized_mom_resid, decay_mom_resid_window) +
        w_vol_ratio * DECAYLINEAR(normalized_vol_ratio, decay_vol_ratio_window) +
        w_illiq * DECAYLINEAR(normalized_illiq, decay_illiq_window) +
        w_log_value_ratio * DECAYLINEAR(normalized_log_value_ratio, decay_log_value_ratio_window) +
        w_lead_lag * DECAYLINEAR(normalized_lead_lag, decay_lead_lag_window) +
        w_intraday_vol * DECAYLINEAR(normalized_intraday_volatility, decay_intraday_vol_window)
    )

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)