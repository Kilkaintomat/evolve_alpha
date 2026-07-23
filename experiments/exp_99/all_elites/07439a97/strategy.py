from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, TS_SUM, SIGN, DELTA, TS_MEAN, ZSCORE, DECAYLINEAR, LOG, SHIFT

# Helper for parameter tuning
# This will be replaced by the harness with actual values during evaluation
class tune:
    @staticmethod
    def suggest_int(name, low, high, step=1):
        return (low + high) // 2 # Default to midpoint for non-tuning runs

    @staticmethod
    def suggest_float(name, low, high, step=None, log=False):
        return (low + high) / 2.0 # Default to midpoint for non-tuning runs

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Tunable Parameters for Decay and Weights ---
    # Decay windows for DECAYLINEAR smoothing. Tunable for signal responsiveness.
    decay_mom_resid_window = tune.suggest_int('decay_mom_resid_window', 10, 30)
    decay_obv_slope_window = tune.suggest_int('decay_obv_slope_window', 5, 20)
    decay_vol_ratio_window = tune.suggest_int('decay_vol_ratio_window', 3, 10)
    decay_illiq_window = tune.suggest_int('decay_illiq_window', 3, 10)
    decay_log_value_ratio_window = tune.suggest_int('decay_log_value_ratio_window', 3, 10)
    decay_overnight_window = tune.suggest_int('decay_overnight_window', 3, 10)

    # Weights for combining normalized factors. Tunable for optimal factor contribution.
    w_mom_resid = tune.suggest_float('w_mom_resid', 0.0, 2.0)
    w_obv_slope = tune.suggest_float('w_obv_slope', 0.0, 2.0)
    w_vol_ratio = tune.suggest_float('w_vol_ratio', 0.0, 2.0)
    w_illiq = tune.suggest_float('w_illiq', 0.0, 2.0)
    w_log_value_ratio = tune.suggest_float('w_log_value_ratio', 0.0, 2.0)
    w_overnight = tune.suggest_float('w_overnight', 0.0, 2.0)

    # --- Residual Momentum Factor (from Parent 1) ---
    ret = panel["ret"].unstack("secid")  # daily total returns
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # daily IMOEX return
    # Calculate rolling beta of each stock to the market over 200 days (tuned from 250)
    # This makes beta more responsive to recent market conditions.
    beta = REGBETA(ret, mkt, 200)
    # Calculate residual returns: actual return minus market-driven return
    # Shift beta by 1 to avoid look-ahead bias, then multiply by market return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))
    # Calculate residual momentum: sum of residual returns over a year minus last month (12-1)
    # Shortened the short-term window for better responsiveness (tuned from 21 to 10).
    mom_resid = TS_SUM(resid, 252) - TS_SUM(resid, 10)

    # --- On-Balance-Volume (OBV) Slope Factor (from Parent 2, modified) ---
    px = panel["adj_close"].unstack("secid")  # adjusted close prices
    vol = panel["volume"].unstack("secid")  # volume in shares
    # Calculate OBV: volume added on up-days, subtracted on down-days.
    # fillna(0.0) handles missing volume, assuming no trade for NaN.
    obv = (SIGN(DELTA(px, 1)) * vol.fillna(0.0)).cumsum()
    # Define a tunable window for OBV slope normalization, adjusted for responsiveness (tuned from 21 to 10)
    vol_norm_window = tune.suggest_int('obv_vol_norm_window', 5, 20)  # Parameterized for future tuning, adjusted for responsiveness
    # Calculate OBV slope over 42 days, normalized by a tunable window times the 90-day mean volume.
    # This aims to identify persistent volume accumulation/distribution and allows for tuning the normalization.
    obv_slope = DELTA(obv, 42) / (vol_norm_window * TS_MEAN(vol, 90))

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

    # --- New Factor: Overnight Price Change ---
    # This factor captures the overnight return, defined as the percentage change from
    # yesterday's close to today's open. Often reflects news or sentiment after market close.
    open_px = panel["open"].unstack("secid")
    close_px = panel["close"].unstack("secid")
    # Calculate the overnight return: (today's open - yesterday's close) / yesterday's close
    overnight_factor = (open_px - SHIFT(close_px, 1)) / SHIFT(close_px, 1)

    # --- Factor Combination ---
    # Normalize all factors using ZSCORE to put them on a comparable scale
    # This ensures neither factor dominates the combined signal due to magnitude differences
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_vol_ratio = ZSCORE(vol_ratio_factor)
    normalized_illiq = ZSCORE(illiq_factor) # Illiquidity factor is already Z-scored
    normalized_log_value_ratio = ZSCORE(log_value_ratio_factor)
    normalized_overnight = ZSCORE(overnight_factor) # Normalize the new overnight factor

    # Combine the normalized factors with explicit weights and DECAYLINEAR smoothing.
    # Explicit weights allow for tuning the contribution of each factor, improving flexibility.
    combined_factor = (
        w_mom_resid * DECAYLINEAR(normalized_mom_resid, decay_mom_resid_window) +
        w_obv_slope * DECAYLINEAR(normalized_obv_slope, decay_obv_slope_window) +
        w_vol_ratio * DECAYLINEAR(normalized_vol_ratio, decay_vol_ratio_window) +
        w_illiq * DECAYLINEAR(normalized_illiq, decay_illiq_window) +
        w_log_value_ratio * DECAYLINEAR(normalized_log_value_ratio, decay_log_value_ratio_window) +
        w_overnight * DECAYLINEAR(normalized_overnight, decay_overnight_window) # Add the new factor
    )

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)