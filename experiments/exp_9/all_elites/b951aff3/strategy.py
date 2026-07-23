from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, TS_SUM, SIGN, DELTA, TS_MEAN, ZSCORE, DECAYLINEAR, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Tunable Parameters for Decay ---
    decay_mom_resid_window = 20 # Decay window for residual momentum, made tunable
    decay_obv_slope_window = 10 # Decay window for OBV slope, introduced as tunable
    decay_vol_ratio_window = 5 # Decay window for log volume ratio, made tunable
    decay_illiq_window = 5 # Decay window for the illiquidity factor
    decay_log_value_ratio_window = 5 # Decay window for the new log value ratio factor
    decay_open_close_window = 10 # Decay window for the new open-close factor

    # --- Tunable Parameters for Factors ---
    # Residual Momentum Factor
    beta_window = 200 # Window for rolling beta calculation
    mom_resid_long_window = 252 # Long-term window for residual momentum
    mom_resid_short_window = 21 # Short-term window for residual momentum, tuned from 10

    # OBV Slope Factor
    obv_delta_window = 42 # Delta window for OBV slope calculation
    obv_vol_norm_window = 10 # Normalization window for OBV slope
    obv_mean_vol_window = 126 # Mean volume window for OBV slope normalization, tuned from 90

    # Log Volume Ratio Factor
    vol_ratio_short_window = 21 # Short window for log volume ratio
    vol_ratio_long_window = 63  # Long window for log volume ratio

    # Log Value Ratio Factor
    value_ratio_short_window = 20 # Short window for log value ratio
    value_ratio_long_window = 60 # Long window for log value ratio

    # Illiquidity Factor
    illiq_ts_mean_window = 42 # TS_MEAN window for illiquidity factor

    # --- Residual Momentum Factor ---
    ret = panel["ret"].unstack("secid")  # daily total returns
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # daily IMOEX return
    # Calculate rolling beta of each stock to the market
    beta = REGBETA(ret, mkt, beta_window)
    # Calculate residual returns: actual return minus market-driven return
    # Shift beta by 1 to avoid look-ahead bias, then multiply by market return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))
    # Calculate residual momentum: sum of residual returns over a long period minus a short period
    mom_resid = TS_SUM(resid, mom_resid_long_window) - TS_SUM(resid, mom_resid_short_window)

    # --- On-Balance-Volume (OBV) Slope Factor ---
    px = panel["adj_close"].unstack("secid")  # adjusted close prices
    vol = panel["volume"].unstack("secid")  # volume in shares
    # Calculate OBV: volume added on up-days, subtracted on down-days.
    # fillna(0.0) handles missing volume, assuming no trade for NaN.
    obv = (SIGN(DELTA(px, 1)) * vol.fillna(0.0)).cumsum()
    # Calculate OBV slope, normalized by a windowed mean volume
    obv_slope = DELTA(obv, obv_delta_window) / (obv_vol_norm_window * TS_MEAN(vol, obv_mean_vol_window))

    # --- Log Volume Ratio Factor ---
    # Compares short-term to long-term cumulative volume to capture liquidity/interest changes
    log_vol_short = LOG(TS_SUM(vol, vol_ratio_short_window))
    log_vol_long = LOG(TS_SUM(vol, vol_ratio_long_window))
    vol_ratio_factor = log_vol_short / log_vol_long

    # --- Residual Illiquidity (Amihud-like) Factor ---
    # Captures idiosyncratic illiquidity using residual returns normalized by trading value.
    value = panel["value"].unstack("secid")  # daily turnover in rubles
    # Calculate absolute residual returns for illiquidity measure
    abs_resid_ret = resid.abs()
    # Amihud-like illiquidity: absolute residual return divided by value, smoothed, then Z-scored.
    # Replace zero values with a small number to avoid division by zero errors.
    illiq_factor = ZSCORE(TS_MEAN(abs_resid_ret.div(value.where(value > 0).replace(0, 1e-9)), illiq_ts_mean_window))

    # --- Log Value Ratio Factor ---
    # Similar to vol_ratio_factor but uses 'value' (turnover) instead of 'volume'.
    log_value_short = LOG(TS_SUM(value, value_ratio_short_window))
    log_value_long = LOG(TS_SUM(value, value_ratio_long_window))
    log_value_ratio_factor = log_value_short / log_value_long

    # --- New Factor: Open-Close Price Difference ---
    # Captures overnight vs. intraday movements, potentially indicating market sentiment shifts.
    open_px = panel["open"].unstack("secid")
    close_px = panel["close"].unstack("secid")
    open_close_diff = close_px - open_px

    # --- Factor Combination ---
    # Normalize all factors using ZSCORE to put them on a comparable scale
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_vol_ratio = ZSCORE(vol_ratio_factor)
    normalized_illiq = ZSCORE(illiq_factor)
    normalized_log_value_ratio = ZSCORE(log_value_ratio_factor)
    normalized_open_close_diff = ZSCORE(open_close_diff)

    # Combine the normalized factors using DECAYLINEAR for adaptive weighting.
    combined_factor = (
        DECAYLINEAR(normalized_mom_resid, decay_mom_resid_window) +
        DECAYLINEAR(normalized_obv_slope, decay_obv_slope_window) +
        DECAYLINEAR(normalized_vol_ratio, decay_vol_ratio_window) +
        DECAYLINEAR(normalized_illiq, decay_illiq_window) +
        DECAYLINEAR(normalized_log_value_ratio, decay_log_value_ratio_window) +
        DECAYLINEAR(normalized_open_close_diff, decay_open_close_window) # Added new open-close factor
    )

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)