from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, TS_SUM, SIGN, DELTA, TS_MEAN, ZSCORE, DECAYLINEAR, LOG, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Tunable Parameters for Decay --- 
    decay_mom_resid_window = 20 # Decay window for residual momentum, made tunable
    decay_obv_slope_window = 10 # Decay window for OBV slope, introduced as tunable
    decay_vol_ratio_window = 5 # Decay window for log volume ratio, made tunable
    decay_illiq_window = 5 # Decay window for the illiquidity factor, made tunable for optimization
    decay_log_value_ratio_window = 5 # Decay window for the new log value ratio factor, made tunable
    decay_overnight_window = 5 # Decay window for the new overnight/intraday factor, made tunable


    # --- Residual Momentum Factor (from Parent 1) ---
    ret = panel["ret"].unstack("secid")  # daily total returns
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # daily IMOEX return

    # Parameterized beta window for more adaptive beta calculation
    beta_window = 126 # Tunable window for REGBETA, to improve beta responsiveness to market regimes
    # Calculate rolling beta of each stock to the market over `beta_window` days
    beta = REGBETA(ret, mkt, beta_window)
    # Calculate residual returns: actual return minus market-driven return
    # Shift beta by 1 to avoid look-ahead bias, then multiply by market return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))

    # Parameterized momentum windows for more adaptive residual momentum
    long_mom_window = 252 # Tunable long window for residual momentum
    short_mom_window = 21 # Tunable short window for residual momentum, allowing optimization of short-term reversal capture
    # Calculate residual momentum: sum of residual returns over a longer window
    # minus the sum over a shorter window to capture longer-term trends while avoiding short-term reversals
    mom_resid = TS_SUM(resid, long_mom_window) - TS_SUM(resid, short_mom_window)

    # --- On-Balance-Volume (OBV) Slope Factor (from Parent 2, modified) ---
    px = panel["adj_close"].unstack("secid")  # adjusted close prices
    vol = panel["volume"].unstack("secid")  # volume in shares
    # Calculate OBV: volume added on up-days, subtracted on down-days.
    # fillna(0.0) handles missing volume, assuming no trade for NaN.
    obv = (SIGN(DELTA(px, 1)) * vol.fillna(0.0)).cumsum()

    # Define tunable windows for OBV slope normalization
    vol_norm_window = 10  # Parameterized slope delta window, adjusted for responsiveness
    mean_vol_window = 90 # Parameterized mean volume window, tuned to improve OBV slope sensitivity
    # Calculate OBV slope over `vol_norm_window` days, normalized by a tunable window
    # times the `mean_vol_window`-day mean volume. This aims to identify persistent
    # volume accumulation/distribution and allows for tuning the normalization.
    obv_slope = DELTA(obv, 42) / (vol_norm_window * TS_MEAN(vol, mean_vol_window))

    # --- Log Volume Ratio Factor ---
    # This factor aims to capture changes in liquidity or investor interest by comparing
    # short-term cumulative volume to long-term cumulative volume, using logarithmic scaling
    # to handle potential skewness in volume data.
    vol_ratio_short_window = 21 # Parameterized short window for future tuning
    vol_ratio_long_window = 63  # Parameterized long window for future tuning
    log_vol_short = LOG(TS_SUM(vol, vol_ratio_short_window)) # Log of short-term cumulative volume
    log_vol_long = LOG(TS_SUM(vol, vol_ratio_long_window))  # Log of long-term cumulative volume
    vol_ratio_factor = log_vol_short / log_vol_long # Ratio of short-term to long-term log volume

    # --- New Factor: Residual Illiquidity (Amihud-like) ---
    # This factor aims to capture idiosyncratic illiquidity, leveraging residual returns
    # and normalizing by trading value. High values indicate higher illiquidity.
    value = panel["value"].unstack("secid")  # daily turnover in rubles
    # Calculate absolute residual returns for illiquidity measure
    abs_resid_ret = resid.abs()
    # Amihud-like illiquidity: absolute residual return divided by value, taking care of division by zero.
    # We add a small epsilon to the denominator to prevent division by zero for zero value bars.
    illiq_factor = abs_resid_ret.div(value.mask(value <= 0, 1e-9))

    # --- New Factor: Log Value Ratio ---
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
    overnight_return = (open_px - SHIFT(close_px, 1)) / SHIFT(close_px, 1)
    intraday_return = (close_px - open_px) / open_px
    overnight_intraday_factor = overnight_return - intraday_return


    # --- Factor Combination ---
    # Normalize all factors using ZSCORE to put them on a comparable scale
    # This ensures neither factor dominates the combined signal due to magnitude differences
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_vol_ratio = ZSCORE(vol_ratio_factor)
    normalized_illiq = ZSCORE(illiq_factor) # Illiquidity factor is Z-scored after calculation
    normalized_log_value_ratio = ZSCORE(log_value_ratio_factor) # Normalize the new log value ratio factor
    normalized_overnight_intraday = ZSCORE(overnight_intraday_factor) # Normalize the new overnight/intraday factor

    # Combine the normalized factors with DECAYLINEAR to allow for optimization of factor contributions.
    # This allows for a more dynamic contribution from each factor.
    combined_factor = (
        DECAYLINEAR(normalized_mom_resid, decay_mom_resid_window) +
        DECAYLINEAR(normalized_obv_slope, decay_obv_slope_window) +
        DECAYLINEAR(normalized_vol_ratio, decay_vol_ratio_window) +
        DECAYLINEAR(normalized_illiq, decay_illiq_window) +
        DECAYLINEAR(normalized_log_value_ratio, decay_log_value_ratio_window) +
        DECAYLINEAR(normalized_overnight_intraday, decay_overnight_window)
    )

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)