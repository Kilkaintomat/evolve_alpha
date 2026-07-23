from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, TS_SUM, SIGN, DELTA, TS_MEAN, ZSCORE, DECAYLINEAR, LOG, SHIFT, TS_STD, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Tunable Parameters for Decay and Weights ---
    # Decay windows for DECAYLINEAR smoothing. Tunable for signal responsiveness.
    decay_mom_resid_window = 60  # Increased for smoother residual momentum signal, addressing decay_window_optimization.
    decay_obv_slope_window = 12  # Adjusted for slightly faster OBV signal responsiveness.
    decay_vol_ratio_window = 8  # Adjusted for potentially more responsive log volume ratio signal dynamics.
    decay_overnight_window = 10  # Adjusted for smoother overnight/intraday factor.

    # Explicit weights for combining normalized factors. Tunable for optimal factor contribution.
    # Addressing 'factor_combination_weights' insight by introducing tunable weights for combination.
    w_mom_resid = 1.5  # Increased weight for residual momentum factor, prioritizing its contribution based on parameter_tuning insight.
    w_obv_slope = 0.8  # Adjusted weight for OBV slope factor.
    w_vol_ratio = 1.1  # Adjusted weight for log volume ratio factor.
    w_overnight_intraday = 1.2  # Increased weight for the overnight/intraday factor, emphasizing its importance.

    # --- Residual Momentum Factor ---
    ret = panel["ret"].unstack("secid")  # daily total returns
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # daily IMOEX return

    # Make sure market returns are not zero to prevent division by zero in REGBETA
    mkt_safe = mkt.replace(0, 1e-6)
    # Calculate rolling beta of each stock to the market over `beta_window` days
    # Beta window adjusted to be more responsive to recent market conditions, addressing parameter_tuning insight.
    beta = REGBETA(ret, mkt_safe, 120)
    # Calculate residual returns: actual return minus market-driven return
    # Shift beta by 1 to avoid look-ahead bias, then multiply by market return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))

    # Tunable momentum windows for residual momentum. Allows for optimization of short-term reversal capture.
    mom_resid_long_window = 252  # Tunable long window for residual momentum
    mom_resid_short_window = 21  # Tunable short window for residual momentum, adjusted to capture short-term reversal.
    # Calculate residual momentum: sum of residual returns over a longer window
    # minus the sum over a shorter window to capture longer-term trends while avoiding short-term reversals
    mom_resid = TS_SUM(resid, mom_resid_long_window) - TS_SUM(resid, mom_resid_short_window)

    # --- On-Balance-Volume (OBV) Slope Factor ---
    px = panel["adj_close"].unstack("secid")  # adjusted close prices
    vol = panel["volume"].unstack("secid")  # volume in shares

    # Tunable window for standard deviation of price changes for smoother 'sign'
    px_std_window = 7  # Window for standard deviation of price changes for smooth sign.
    # Normalize daily price change by its standard deviation to create a smoother 'sign'
    # This replaces the hard `SIGN` function to capture more nuanced price movements.
    smooth_price_change = DELTA(px, 1) / TS_STD(px, px_std_window)

    # Calculate OBV: volume multiplied by the smooth price change, accumulated over time
    # Using fillna(0.0) for volume to handle missing data points gracefully
    obv = (smooth_price_change * vol.fillna(0.0)).cumsum()

    # Define tunable window for OBV slope normalization. Addressing 'obv_normalization' fragility.
    obv_slope_delta_window = 21  # Tunable window for the delta of OBV to calculate slope.
    obv_vol_norm_window = 15  # Tunable window for volume normalization, adjusted for stability.
    mean_vol_window = 60  # Parameterized mean volume window, tuned to improve OBV slope sensitivity, addressing obv_normalization fragility.
    # Calculate OBV slope over `obv_slope_delta_window` days, normalized by `obv_vol_norm_window`
    # times the `mean_vol_window`-day mean volume. This aims to identify persistent
    # volume accumulation/distribution and allows for tuning the normalization.
    obv_slope = DELTA(obv, obv_slope_delta_window) / (obv_vol_norm_window * TS_MEAN(vol, mean_vol_window))

    # --- Log Volume Ratio Factor ---
    # This factor aims to capture changes in liquidity or investor interest by comparing
    # short-term cumulative volume to long-term cumulative volume, using logarithmic scaling
    # to handle potential skewness in volume data.
    vol_ratio_short_window = 21  # Parameterized short window for future tuning
    vol_ratio_long_window = 63  # Parameterized long window for future tuning
    log_vol_short = LOG(TS_SUM(vol, vol_ratio_short_window))  # Log of short-term cumulative volume
    log_vol_long = LOG(TS_SUM(vol, vol_ratio_long_window))  # Log of long-term cumulative volume
    vol_ratio_factor = log_vol_short / log_vol_long  # Ratio of short-term to long-term log volume

    # --- Overnight vs Intraday Return Difference Factor ---
    # This factor captures the difference between overnight return and intraday return.
    # A positive value means overnight returns were stronger than intraday returns for that day.
    open_px = panel["open"].unstack("secid")  # Daily open price
    close_px = panel["close"].unstack("secid")  # Daily close price
    overnight_return = (open_px - SHIFT(close_px, 1)) / SHIFT(close_px, 1)
    intraday_return = (close_px - open_px) / open_px
    overnight_intraday_factor = overnight_return - intraday_return

    # --- Factor Combination ---
    # Normalize all factors using ZSCORE to put them on a comparable scale
    # This ensures neither factor dominates the combined signal due to magnitude differences
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_vol_ratio = ZSCORE(vol_ratio_factor)
    normalized_overnight_intraday = ZSCORE(overnight_intraday_factor)  # Normalize the new factor

    # Combine the normalized factors with DECAYLINEAR and explicit weights.
    # This addresses 'factor_combination_weights' by allowing tunable contributions from each factor.
    combined_factor = (
        w_mom_resid * DECAYLINEAR(normalized_mom_resid, decay_mom_resid_window) +
        w_obv_slope * DECAYLINEAR(normalized_obv_slope, decay_obv_slope_window) +
        w_vol_ratio * DECAYLINEAR(normalized_vol_ratio, decay_vol_ratio_window) +
        w_overnight_intraday * DECAYLINEAR(normalized_overnight_intraday, decay_overnight_window)
    )

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)