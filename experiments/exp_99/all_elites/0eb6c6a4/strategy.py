from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, TS_SUM, SIGN, DELTA, TS_MEAN, ZSCORE, DECAYLINEAR, LOG, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Tunable Parameter Weights for Factor Combination ---
    # These weights allow for explicit control over each factor's contribution to the final signal.
    w_mom_resid = 1.0  # Tunable weight for residual momentum
    w_obv_slope = 1.0  # Tunable weight for OBV slope
    w_vol_ratio = 1.0  # Tunable weight for log volume ratio
    w_overnight_intraday = 1.0 # Tunable weight for overnight/intraday factor
    w_overnight_ratio = 1.0 # Tunable weight for the new overnight ratio factor

    # --- Tunable Parameters for Decay ---
    decay_mom_resid_window = 20 # Decay window for residual momentum, made tunable
    decay_obv_slope_window = 10 # Decay window for OBV slope, introduced as tunable
    decay_vol_ratio_window = 5 # Decay window for log volume ratio, made tunable
    decay_overnight_window = 5 # Decay window for the new overnight/intraday factor
    decay_overnight_ratio_window = 5 # Decay window for the new overnight ratio factor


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
    obv_slope = DELTA(obv, vol_norm_window) / (vol_norm_window * TS_MEAN(vol, mean_vol_window))

    # --- Log Volume Ratio Factor ---
    # This factor aims to capture changes in liquidity or investor interest by comparing
    # short-term cumulative volume to long-term cumulative volume, using logarithmic scaling
    # to handle potential skewness in volume data.
    vol_ratio_short_window = 21 # Parameterized short window for future tuning
    vol_ratio_long_window = 63  # Parameterized long window for future tuning
    log_vol_short = LOG(TS_SUM(vol, vol_ratio_short_window)) # Log of short-term cumulative volume
    log_vol_long = LOG(TS_SUM(vol, vol_ratio_long_window))  # Log of long-term cumulative volume
    vol_ratio_factor = log_vol_short / log_vol_long # Ratio of short-term to long-term log volume

    # --- Overnight vs Intraday Return Difference ---
    # This factor captures the difference between overnight return and intraday return.
    # It's computed as (open_t - close_{t-1}) / close_{t-1} - (close_t - open_t) / open_t.
    open_px = panel["open"].unstack("secid") # Daily open price
    close_px = panel["close"].unstack("secid") # Daily close price
    overnight_return = (open_px - SHIFT(close_px, 1)) / SHIFT(close_px, 1)
    intraday_return = (close_px - open_px) / open_px
    overnight_intraday_factor = overnight_return - intraday_return

    # --- New Factor: Overnight Return Ratio ---
    # This factor captures the ratio of overnight return to the absolute intraday return.
    # It aims to identify situations where overnight moves are disproportionately large
    # compared to intraday activity, or vice-versa.
    # Add a small epsilon to avoid division by zero when intraday_return is 0.
    overnight_ratio_factor = overnight_return / intraday_return.abs().replace(0, 1e-9)


    # --- Factor Combination ---
    # Normalize all factors using ZSCORE to put them on a comparable scale
    # This ensures neither factor dominates the combined signal due to magnitude differences
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_vol_ratio = ZSCORE(vol_ratio_factor)
    normalized_overnight_intraday = ZSCORE(overnight_intraday_factor) # Normalize the new factor
    normalized_overnight_ratio = ZSCORE(overnight_ratio_factor) # Normalize the new overnight ratio factor

    # Combine the normalized factors with explicit weights and DECAYLINEAR smoothing.
    # Explicit weights allow for tuning the contribution of each factor, improving flexibility.
    combined_factor = (
        w_mom_resid * DECAYLINEAR(normalized_mom_resid, decay_mom_resid_window) +
        w_obv_slope * DECAYLINEAR(normalized_obv_slope, decay_obv_slope_window) +
        w_vol_ratio * DECAYLINEAR(normalized_vol_ratio, decay_vol_ratio_window) +
        w_overnight_intraday * DECAYLINEAR(normalized_overnight_intraday, decay_overnight_window) +
        w_overnight_ratio * DECAYLINEAR(normalized_overnight_ratio, decay_overnight_ratio_window)
    )

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)