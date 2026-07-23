from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, TS_SUM, SIGN, DELTA, TS_MEAN, ZSCORE, DECAYLINEAR, LOG, SHIFT, TS_STD, EMA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Tunable Parameters for Decay and Weights ---
    # Decay windows for DECAYLINEAR smoothing. Tunable for signal responsiveness.
    # Adjusted to 60 for smoother signal, aligning with 'slow and smooth' strategy.
    decay_mom_resid_window = 60
    # Decay window for OBV slope, introduced as tunable. Adjusted to 20 for a smoother OBV signal.
    decay_obv_slope_window = 20
    # Decay window for log volume ratio, made tunable.
    decay_vol_ratio_window = 12
    # Decay window for the new overnight/intraday factor
    decay_overnight_window = 5
    # Decay window for the new abnormal volume factor, now explicitly tunable.
    decay_abnormal_vol_window = 10
    # Decay window for the newly introduced daily volatility standard deviation factor.
    decay_daily_vol_std_window = 10

    # Weights for combining normalized factors. Tunable for optimal factor contribution.
    # Addressing 'factor_combination_weights' by allowing explicit tuning of factor importance.
    # Increased to 1.5 to prioritize this strong contributing factor.
    w_mom_resid = 1.5
    # Tunable weight for OBV slope factor
    w_obv_slope = 1.0
    # Tunable weight for log volume ratio factor
    w_vol_ratio = 1.0
    # Tunable weight for the combined overnight/intraday factor
    w_overnight_intraday = 1.0
    # Tunable weight for the new abnormal volume factor
    w_abnormal_vol = 1.0
    # Tunable weight for the new daily volatility standard deviation factor.
    w_daily_vol_std = 1.0

    # --- Residual Momentum Factor ---
    ret = panel["ret"].unstack("secid")  # daily total returns
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # daily IMOEX return

    # Parameterized beta window for more adaptive beta calculation
    # Tunable window for REGBETA, to improve beta responsiveness to market regimes
    beta_window = 126
    # Calculate rolling beta of each stock to the market over `beta_window` days
    beta = REGBETA(ret, mkt, beta_window)
    # Calculate residual returns: actual return minus market-driven return
    # Shift beta by 1 to avoid look-ahead bias, then multiply by market return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))

    # Parameterized momentum windows for more adaptive residual momentum
    long_mom_window = 252  # Tunable long window for residual momentum
    # Tunable short window for residual momentum, allowing optimization of short-term reversal capture
    short_mom_window = 21
    # Calculate residual momentum: sum of residual returns over a longer window
    # minus the sum over a shorter window to capture longer-term trends while avoiding short-term reversals
    mom_resid = TS_SUM(resid, long_mom_window) - TS_SUM(resid, short_mom_window)

    # --- On-Balance-Volume (OBV) Slope Factor (modified) ---
    px = panel["adj_close"].unstack("secid")  # adjusted close prices
    vol = panel["volume"].unstack("secid")  # volume in shares

    # Tunable window for standard deviation of price changes for smoother 'sign'
    px_std_window = 5  # Window for standard deviation of price changes for smooth sign.
    # Normalize daily price change by its standard deviation to create a smoother 'sign'
    # This replaces the hard `SIGN` function to capture more nuanced price movements.
    # Added ZSCORE to smooth_price_change for better normalization before OBV calculation.
    smooth_price_change = ZSCORE(DELTA(px, 1) / TS_STD(px, px_std_window))

    # Calculate OBV: volume multiplied by the smooth price change, accumulated over time
    # Using fillna(0.0) for volume to handle missing data points gracefully
    obv = (smooth_price_change * vol.fillna(0.0)).cumsum()

    # Define tunable windows for OBV slope normalization
    obv_slope_delta_window = 21  # Tunable window for the delta of OBV to calculate slope. Replaces fixed 42.
    vol_norm_window = 1  # Parameterized slope delta window, adjusted for responsiveness.
    mean_vol_window = 90  # Parameterized mean volume window, tuned to improve OBV slope sensitivity
    # Calculate OBV slope over `obv_slope_delta_window` days, normalized by `vol_norm_window`
    # times the `mean_vol_window`-day mean volume. This aims to identify persistent
    # volume accumulation/distribution and allows for tuning the normalization.
    obv_slope = DELTA(obv, obv_slope_delta_window) / (vol_norm_window * TS_MEAN(vol, mean_vol_window))

    # --- Log Volume Ratio Factor ---
    # This factor aims to capture changes in liquidity or investor interest by comparing
    # short-term cumulative volume to long-term cumulative volume, using logarithmic scaling
    # to handle potential skewness in volume data.
    vol_ratio_short_window = 21  # Parameterized short window for future tuning
    vol_ratio_long_window = 63  # Parameterized long window for future tuning
    log_vol_short = LOG(TS_SUM(vol, vol_ratio_short_window))  # Log of short-term cumulative volume
    log_vol_long = LOG(TS_SUM(vol, vol_ratio_long_window))  # Log of long-term cumulative volume
    vol_ratio_factor = log_vol_short / log_vol_long  # Ratio of short-term to long-term log volume

    # --- New Factor: Overnight vs Intraday Return Difference ---
    # This factor captures the difference between overnight return and intraday return.
    # It's computed as (open_t - close_{t-1}) / close_{t-1} - (close_t - open_t) / open_t.
    # A positive value means overnight returns were stronger than intraday returns for that day.
    open_px = panel["open"].unstack("secid")  # Daily open price
    close_px = panel["close"].unstack("secid")  # Daily close price
    overnight_return = (open_px - SHIFT(close_px, 1)) / SHIFT(close_px, 1)
    intraday_return = (close_px - open_px) / open_px
    overnight_intraday_factor = overnight_return - intraday_return

    # --- New Factor: Abnormal Volume (EWMA-based) ---
    # This factor identifies periods where current volume significantly deviates from its exponentially weighted historical average.
    # Using EWMA provides a more responsive and less noisy baseline compared to simple moving average.
    abnormal_vol_ewma_window = 20 # Tunable window for EWMA in abnormal volume calculation.
    ewma_vol = EMA(vol, abnormal_vol_ewma_window) # Calculate EWMA of volume
    abnormal_vol_factor = (vol / ewma_vol) - 1 # Deviation from EWMA of volume

    # --- New Factor: Daily Volatility Standard Deviation ---
    # Captures the standard deviation of daily returns over a short window, reflecting short-term volatility.
    daily_vol_std_window = 5 # Window for calculating daily volatility standard deviation.
    daily_vol_std_factor = TS_STD(ret, daily_vol_std_window)

    # --- Factor Combination ---
    # Normalize all factors using ZSCORE to put them on a comparable scale
    # This ensures neither factor dominates the combined signal due to magnitude differences
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_vol_ratio = ZSCORE(vol_ratio_factor)
    normalized_overnight_intraday = ZSCORE(overnight_intraday_factor)  # Normalize the new factor
    normalized_abnormal_vol = ZSCORE(abnormal_vol_factor) # Normalize EWMA-based abnormal volume factor
    normalized_daily_vol_std = ZSCORE(daily_vol_std_factor) # Normalize the new daily volatility factor

    # Combine the normalized factors with explicit weights and DECAYLINEAR smoothing.
    # Explicit weights allow for tuning the contribution of each factor, improving flexibility.
    combined_factor = (
        w_mom_resid * DECAYLINEAR(normalized_mom_resid, decay_mom_resid_window) +
        w_obv_slope * DECAYLINEAR(normalized_obv_slope, decay_obv_slope_window) +
        w_vol_ratio * DECAYLINEAR(normalized_vol_ratio, decay_vol_ratio_window) +
        w_overnight_intraday * DECAYLINEAR(normalized_overnight_intraday, decay_overnight_window) +
        w_abnormal_vol * DECAYLINEAR(normalized_abnormal_vol, decay_abnormal_vol_window) +
        w_daily_vol_std * DECAYLINEAR(normalized_daily_vol_std, decay_daily_vol_std_window)
    )

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)