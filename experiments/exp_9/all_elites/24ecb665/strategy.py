from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, TS_SUM, SIGN, DELTA, TS_MEAN, ZSCORE, DECAYLINEAR, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Tunable Parameters for Decay and Weights ---
    decay_mom_resid_window = 20  # Decay window for residual momentum, made tunable
    decay_obv_slope_window = 10  # Decay window for OBV slope, introduced as tunable
    decay_vol_ratio_window = 5  # Decay window for log volume ratio, made tunable
    decay_illiq_window = 5 # Decay window for residual illiquidity

    # Weights for combining normalized factors. Tunable for optimal factor contribution.
    w_mom_resid = 1.0 # Tunable weight for residual momentum
    w_obv_slope = 1.0 # Tunable weight for OBV slope
    w_vol_ratio = 1.0 # Tunable weight for log volume ratio
    w_illiq = 1.0     # Tunable weight for the residual illiquidity factor

    # OBV normalization window. Tunable for OBV slope sensitivity.
    obv_normalization_window = 10 # Tunable parameter for OBV slope normalization

    # Log Volume Ratio window parameters
    vol_ratio_short_window = 21 # Parameterized short window for future tuning
    vol_ratio_long_window = 63  # Parameterized long window for future tuning

    # --- Residual Momentum Factor ---
    ret = panel["ret"].unstack("secid")  # daily total returns
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # daily IMOEX return
    # Calculate rolling beta of each stock to the market over 126 days for increased responsiveness
    beta = REGBETA(ret, mkt, 126)
    # Calculate residual returns: actual return minus market-driven return
    # Shift beta by 1 to avoid look-ahead bias, then multiply by market return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))
    # Calculate residual momentum: sum of residual returns over a year minus last month (12-1)
    mom_resid = TS_SUM(resid, 252) - TS_SUM(resid, 10)

    # --- On-Balance-Volume (OBV) Slope Factor ---
    px = panel["adj_close"].unstack("secid")  # adjusted close prices
    vol = panel["volume"].unstack("secid")  # volume in shares
    # Calculate OBV: volume added on up-days, subtracted on down-days.
    # fillna(0.0) handles missing volume, assuming no trade for NaN.
    obv = (SIGN(DELTA(px, 1)) * vol.fillna(0.0)).cumsum()
    # Calculate OBV slope over 42 days, normalized by the tunable obv_normalization_window times the 90-day mean volume.
    # This aims to identify persistent volume accumulation/distribution and allows for tuning the normalization.
    obv_slope = DELTA(obv, 42) / (obv_normalization_window * TS_MEAN(vol, 90))

    # --- Log Volume Ratio Factor ---
    # This factor aims to capture changes in liquidity or investor interest by comparing
    # short-term cumulative volume to long-term cumulative volume, using logarithmic scaling
    # to handle potential skewness in volume data.
    log_vol_short = LOG(TS_SUM(vol, vol_ratio_short_window)) # Log of short-term cumulative volume
    log_vol_long = LOG(TS_SUM(vol, vol_ratio_long_window))  # Log of long-term cumulative volume
    vol_ratio_factor = log_vol_short / log_vol_long # Ratio of short-term to long-term log volume

    # --- Residual Illiquidity (Amihud-like) Factor ---
    # This factor aims to capture idiosyncratic illiquidity, leveraging residual returns
    # and normalizing by trading value. High values indicate higher illiquidity.
    value = panel["value"].unstack("secid") # daily turnover in rubles
    # Calculate absolute residual returns for illiquidity measure
    abs_resid_ret = resid.abs()
    # Amihud-like illiquidity: absolute residual return divided by value, smoothed over 42 days.
    # Replace zero values with a small number to avoid division by zero errors.
    illiq_factor = TS_MEAN(abs_resid_ret.div(value.where(value > 0).replace(0, 1e-9)), 42)

    # --- Factor Combination ---
    # Normalize all factors using ZSCORE to put them on a comparable scale
    # This ensures neither factor dominates the combined signal due to magnitude differences
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_vol_ratio = ZSCORE(vol_ratio_factor)
    normalized_illiq = ZSCORE(illiq_factor)

    # Combine the normalized factors with explicit weights and DECAYLINEAR smoothing.
    # Explicit weights allow for tuning the contribution of each factor, improving flexibility.
    combined_factor = (
        w_mom_resid * DECAYLINEAR(normalized_mom_resid, decay_mom_resid_window) +
        w_obv_slope * DECAYLINEAR(normalized_obv_slope, decay_obv_slope_window) +
        w_vol_ratio * DECAYLINEAR(normalized_vol_ratio, decay_vol_ratio_window) +
        w_illiq * DECAYLINEAR(normalized_illiq, decay_illiq_window)
    )

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)