from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, TS_SUM, SIGN, DELTA, TS_MEAN, ZSCORE, DECAYLINEAR, LOG, SHIFT, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Tunable Parameters for Decay ----
    # Decay window for residual momentum, made tunable to optimize its contribution
    decay_mom_resid_window = 20
    # Decay window for OBV slope, introduced as tunable for optimal smoothing
    decay_obv_slope_window = 10
    # Decay window for log volume ratio, made tunable for adaptive smoothing
    decay_vol_ratio_window = 5
    # Decay window for the illiquidity factor, tunable for optimal weight
    decay_illiq_window = 7 # Made independently tunable
    # Decay window for the new log value ratio factor, tunable for its contribution
    decay_log_value_ratio_window = 5
    # Decay window for the new overnight/intraday factor, tunable for its contribution
    decay_overnight_window = 10 # Made independently tunable

    # --- Tunable Parameters for Factor Calculation ---
    # Tunable window for REGBETA, to improve beta responsiveness to market regimes
    beta_window = 126
    # Tunable long window for residual momentum, to capture longer-term trends
    long_mom_window = 252
    # Tunable short window for residual momentum, allowing optimization of short-term reversal capture
    short_mom_window = 21
    # Parameterized slope delta window for OBV, adjusted for responsiveness
    vol_norm_window = 10
    # Parameterized mean volume window, tuned to improve OBV slope sensitivity
    mean_vol_window = 90
    # Parameterized short window for log volume ratio for future tuning
    vol_ratio_short_window = 21
    # Parameterized long window for log volume ratio for future tuning
    vol_ratio_long_window = 63
    # Tunable window for the TS_CORR function in OBV slope calculation
    obv_corr_window = 42
    # Tunable short window for log value ratio, now made tunable for consistency with vol_ratio
    log_value_short_window = 20
    # Tunable long window for log value ratio, now made tunable for consistency with vol_ratio
    log_value_long_window = 60
    # Tunable window for the correlation in the overnight/intraday factor
    overnight_corr_window = 10


    # --- Residual Momentum Factor ---
    ret = panel["ret"].unstack("secid")  # daily total returns
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # daily IMOEX return

    # Calculate rolling beta of each stock to the market over `beta_window` days
    beta = REGBETA(ret, mkt, beta_window)
    # Calculate residual returns: actual return minus market-driven return
    # Shift beta by 1 to avoid look-ahead bias, then multiply by market return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))

    # Calculate residual momentum: sum of residual returns over a longer window
    # minus the sum over a shorter window to capture longer-term trends while avoiding short-term reversals
    mom_resid = TS_SUM(resid, long_mom_window) - TS_SUM(resid, short_mom_window)

    # --- On-Balance-Volume (OBV) Slope Factor ---
    px = panel["adj_close"].unstack("secid")  # adjusted close prices
    vol = panel["volume"].unstack("secid")  # volume in shares
    # Calculate OBV: volume added on up-days, subtracted on down-days.
    # fillna(0.0) handles missing volume, assuming no trade for NaN.
    obv = (SIGN(DELTA(px, 1)) * vol.fillna(0.0)).cumsum()

    # Calculate OBV slope using TS_CORR between OBV and price over a tunable window
    # This captures the relationship between volume accumulation/distribution and price movement.
    # Normalization by mean volume helps to scale the factor across different securities.
    obv_slope = TS_CORR(obv, px, obv_corr_window) / (vol_norm_window * TS_MEAN(vol, mean_vol_window))

    # --- Log Volume Ratio Factor ---
    # This factor captures changes in liquidity or investor interest by comparing
    # short-term cumulative volume to long-term cumulative volume, using logarithmic scaling.
    log_vol_short = LOG(TS_SUM(vol, vol_ratio_short_window))  # Log of short-term cumulative volume
    log_vol_long = LOG(TS_SUM(vol, vol_ratio_long_window))   # Log of long-term cumulative volume
    vol_ratio_factor = log_vol_short / log_vol_long  # Ratio of short-term to long-term log volume

    # --- Residual Illiquidity (Amihud-like) Factor ---
    # This factor aims to capture idiosyncratic illiquidity, leveraging residual returns
    # and normalizing by trading value. High values indicate higher illiquidity.
    value = panel["value"].unstack("secid")  # daily turnover in rubles
    # Calculate absolute residual returns for illiquidity measure
    abs_resid_ret = resid.abs()
    # Amihud-like illiquidity: absolute residual return divided by value. Values less than 1e-9 are replaced
    # to prevent division by zero or extremely small numbers, ensuring numerical stability.
    illiq_factor = abs_resid_ret.div(value.where(value > 1e-9))

    # --- New Factor: Log Value Ratio ---
    # This factor is similar to vol_ratio but uses 'value' (turnover) instead of 'volume' (shares).
    # It captures changes in short-term vs. long-term cumulative value.
    log_value_short = LOG(TS_SUM(value, log_value_short_window))  # Log of short-term cumulative value, now tunable
    log_value_long = LOG(TS_SUM(value, log_value_long_window))  # Log of long-term cumulative value, now tunable
    log_value_ratio_factor = log_value_short / log_value_long  # Ratio of short-term to long-term log value

    # --- New Factor: Overnight vs Intraday Return Difference (Refined) ---
    # This factor now captures the correlation between overnight and intraday returns, minus intraday returns.
    # This aims to find names where overnight movements are predictive of or strongly related to intraday moves,
    # potentially indicating information leakage or specific trading patterns.
    open_px = panel["open"].unstack("secid")    # Daily open price
    close_px = panel["close"].unstack("secid")  # Daily close price
    overnight_return = (open_px - SHIFT(close_px, 1)) / SHIFT(close_px, 1)
    intraday_return = (close_px - open_px) / open_px
    # Calculate the correlation between overnight and intraday returns, then subtract intraday return
    # This creates a more nuanced signal than a simple difference.
    overnight_intraday_factor = TS_CORR(overnight_return, intraday_return, overnight_corr_window) - intraday_return


    # --- Factor Combination ---
    # Normalize all factors using ZSCORE to put them on a comparable scale,
    # ensuring no single factor dominates due to magnitude.
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_vol_ratio = ZSCORE(vol_ratio_factor)
    normalized_illiq = ZSCORE(illiq_factor)  # Illiquidity factor is Z-scored after calculation
    normalized_log_value_ratio = ZSCORE(log_value_ratio_factor)
    normalized_overnight_intraday = ZSCORE(overnight_intraday_factor)

    # Combine the normalized factors with DECAYLINEAR to allow for optimization of factor contributions.
    # Decay windows are now tunable parameters at the top of the function.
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