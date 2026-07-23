from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, TS_SUM, SIGN, DELTA, TS_MEAN, ZSCORE, DECAYLINEAR, LOG


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Tunable Parameters for Decay ---
    # Decay windows for each factor, made tunable for optimization
    decay_mom_resid_window = 20
    decay_obv_slope_window = 10
    decay_vol_ratio_window = 5

    # --- Residual Momentum Factor ---
    ret = panel["ret"].unstack("secid")  # daily total returns
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # daily IMOEX return
    # Calculate rolling beta of each stock to the market over 126 days (tuned from 200)
    # This makes beta more responsive to recent market conditions, addressing 'parameter_tuning' rigidity.
    beta = REGBETA(ret, mkt, 126)
    # Calculate residual returns: actual return minus market-driven return
    # Shift beta by 1 to avoid look-ahead bias, then multiply by market return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))
    # Calculate residual momentum: sum of residual returns over a year minus last month
    # The short-term window for residual momentum is 10 days, capturing fast reversals.
    mom_resid = TS_SUM(resid, 252) - TS_SUM(resid, 10)

    # --- On-Balance-Volume (OBV) Slope Factor ---
    px = panel["adj_close"].unstack("secid")  # adjusted close prices
    vol = panel["volume"].unstack("secid")  # volume in shares
    # Calculate OBV: volume added on up-days, subtracted on down-days.
    # fillna(0.0) handles missing volume, assuming no trade for NaN.
    obv = (SIGN(DELTA(px, 1)) * vol.fillna(0.0)).cumsum()
    # Calculate OBV slope over 42 days, normalized by the 126-day mean volume.
    # This aims to identify persistent volume accumulation/distribution and tunes the normalization strategy.
    obv_slope = DELTA(obv, 42) / (TS_MEAN(vol, 126))

    # --- Log Volume Ratio Factor ---
    # This factor aims to capture changes in liquidity or investor interest by comparing
    # short-term cumulative volume to long-term cumulative volume, using logarithmic scaling
    # to handle potential skewness in volume data.
    # Adjusted windows to 42 and 126 to capture medium-term liquidity shifts, addressing 'log_volume_ratio_parameters' rigidity.
    vol_ratio_short_window = 42
    vol_ratio_long_window = 126
    log_vol_short = LOG(TS_SUM(vol, vol_ratio_short_window))  # Log of short-term cumulative volume
    log_vol_long = LOG(TS_SUM(vol, vol_ratio_long_window))  # Log of long-term cumulative volume
    vol_ratio_factor = log_vol_short / log_vol_long  # Ratio of short-term to long-term log volume

    # --- Factor Combination ---
    # Normalize all factors using ZSCORE to put them on a comparable scale
    # This ensures neither factor dominates the combined signal due to magnitude differences
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_vol_ratio = ZSCORE(vol_ratio_factor)

    # Combine the normalized factors using DECAYLINEAR. This emphasizes recent observations,
    # making the combined factor more adaptive and responsive to current market conditions.
    combined_factor = (
        DECAYLINEAR(normalized_mom_resid, decay_mom_resid_window) +
        DECAYLINEAR(normalized_obv_slope, decay_obv_slope_window) +
        DECAYLINEAR(normalized_vol_ratio, decay_vol_ratio_window)
    )

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)