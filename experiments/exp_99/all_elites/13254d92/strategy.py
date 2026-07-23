from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, TS_SUM, SIGN, DELTA, TS_MEAN, ZSCORE, DECAYLINEAR, LOG, TS_STD


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Tunable Parameters for Decay ---
    decay_mom_resid_window = 20  # Decay window for residual momentum, made tunable
    decay_obv_slope_window = 10  # Decay window for OBV slope, introduced as tunable
    decay_vol_ratio_window = 5  # Decay window for log volume ratio, made tunable

    # --- Tunable Parameters for Factor Calculation ---
    beta_window = 200  # Window for REGBETA calculation, now tunable
    # New tunable parameters for OBV slope normalization window
    obv_slope_std_window = 20 # Window for TS_STD in OBV slope normalization, now tunable
    obv_slope_mean_window = 90 # Window for TS_MEAN in OBV slope normalization, kept for potential future use

    # --- Residual Momentum Factor (from Parent 1) ---
    ret = panel["ret"]
    mkt = panel["mkt_ret"]
    # Calculate rolling beta of each stock to the market over `beta_window` days.
    # Making this tunable allows for optimizing responsiveness to market conditions.
    beta = REGBETA(ret, mkt, beta_window)
    # Calculate residual returns: actual return minus market-driven return
    # Shift beta by 1 to avoid look-ahead bias, then multiply by market return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))
    # Calculate residual momentum: sum of residual returns over a year minus last month (12-1)
    # Shortened the short-term window for better responsiveness (tuned from 21 to 10).
    mom_resid = TS_SUM(resid, 252) - TS_SUM(resid, 10)

    # --- On-Balance-Volume (OBV) Slope Factor (from Parent 2, modified) ---
    px = panel["adj_close"]
    vol = panel["volume"]
    # Calculate OBV: volume added on up-days, subtracted on down-days.
    # fillna(0.0) handles missing volume, assuming no trade for NaN.
    obv = (SIGN(DELTA(px, 1)) * vol.fillna(0.0)).cumsum()
    # Calculate OBV slope over 42 days, normalized by the standard deviation of volume over a tunable window.
    # This aims to identify persistent volume accumulation/distribution and allows for tuning the normalization.
    # Changed from TS_MEAN to TS_STD for normalization, addressing 'obv_normalization_method' insight.
    obv_slope = DELTA(obv, 42) / (obv_slope_std_window * TS_STD(vol, obv_slope_std_window))

    # --- New Factor: Log Volume Ratio ---
    # This factor aims to capture changes in liquidity or investor interest by comparing
    # short-term cumulative volume to long-term cumulative volume, using logarithmic scaling
    # to handle potential skewness in volume data.
    vol_ratio_short_window = 21  # Parameterized short window for future tuning
    vol_ratio_long_window = 63  # Parameterized long window for future tuning
    # Changed the calculation to LOG of the ratio of summed volumes, addressing 'log_volume_ratio_logic' insight.
    vol_ratio_factor = LOG(TS_SUM(vol, vol_ratio_short_window) / TS_SUM(vol, vol_ratio_long_window))

    # --- Factor Combination ---
    # Normalize all factors using ZSCORE to put them on a comparable scale
    # This ensures neither factor dominates the combined signal due to magnitude differences
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_vol_ratio = ZSCORE(vol_ratio_factor)

    # Combine the normalized factors. The new volume factor is weighted using DECAYLINEAR
    # to give more emphasis to recent observations, making the combination more adaptive than simple addition.
    # This allows for a more dynamic contribution from the new factor.
    # Applied DECAYLINEAR to OBV slope as well to generalize adaptive weighting.
    combined_factor = (
        DECAYLINEAR(normalized_mom_resid, decay_mom_resid_window)
        + DECAYLINEAR(normalized_obv_slope, decay_obv_slope_window)
        + DECAYLINEAR(normalized_vol_ratio, decay_vol_ratio_window)
    )

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)