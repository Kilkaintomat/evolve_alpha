from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, TS_SUM, SIGN, DELTA, TS_MEAN, ZSCORE, DECAYLINEAR, LOG


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Residual Momentum Factor (from Parent 1) ---
    ret = panel["ret"].unstack("secid")  # daily total returns
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # daily IMOEX return
    # Calculate rolling beta of each stock to the market over 250 days
    beta = REGBETA(ret, mkt, 250)
    # Calculate residual returns: actual return minus market-driven return
    # Shift beta by 1 to avoid look-ahead bias, then multiply by market return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))
    # Calculate residual momentum: sum of residual returns over a year minus last month (12-1)
    # This captures the longer-term trend while avoiding short-term reversals
    mom_resid = TS_SUM(resid, 252) - TS_SUM(resid, 21)

    # --- On-Balance-Volume (OBV) Slope Factor (from Parent 2, modified) ---
    px = panel["adj_close"].unstack("secid")  # adjusted close prices
    vol = panel["volume"].unstack("secid")  # volume in shares
    # Calculate OBV: volume added on up-days, subtracted on down-days.
    # fillna(0.0) handles missing volume, assuming no trade for NaN.
    obv = (SIGN(DELTA(px, 1)) * vol.fillna(0.0)).cumsum()
    # Define a tunable window for OBV slope normalization instead of a fixed 42.0
    vol_norm_window = 21  # Parameterized for future tuning, adjusted for responsiveness
    # Calculate OBV slope over 42 days, normalized by a tunable window times the 126-day mean volume.
    # This aims to identify persistent volume accumulation/distribution and allows for tuning the normalization.
    obv_slope = DELTA(obv, 42) / (vol_norm_window * TS_MEAN(vol, 126))

    # --- New Factor: Log Volume Ratio ---
    # This factor aims to capture changes in liquidity or investor interest by comparing
    # short-term cumulative volume to long-term cumulative volume, using logarithmic scaling
    # to handle potential skewness in volume data.
    vol_ratio_short_window = 21 # Parameterized short window for future tuning
    vol_ratio_long_window = 63  # Parameterized long window for future tuning
    log_vol_short = LOG(TS_SUM(vol, vol_ratio_short_window)) # Log of short-term cumulative volume
    log_vol_long = LOG(TS_SUM(vol, vol_ratio_long_window))  # Log of long-term cumulative volume
    vol_ratio_factor = log_vol_short / log_vol_long # Ratio of short-term to long-term log volume

    # --- Factor Combination ---
    # Normalize all factors using ZSCORE to put them on a comparable scale
    # This ensures neither factor dominates the combined signal due to magnitude differences
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_vol_ratio = ZSCORE(vol_ratio_factor)

    # Combine the normalized factors. The new volume factor is weighted using DECAYLINEAR
    # to give more emphasis to recent observations, making the combination more adaptive than simple addition.
    # This allows for a more dynamic contribution from the new factor.
    # Introduced DECAYLINEAR to residual momentum and adjusted its window for volume ratio.
    combined_factor = DECAYLINEAR(normalized_mom_resid, 20) + normalized_obv_slope + DECAYLINEAR(normalized_vol_ratio, 5)

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)