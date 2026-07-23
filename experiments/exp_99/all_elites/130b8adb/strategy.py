from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, TS_SUM, SIGN, DELTA, TS_MEAN, ZSCORE, DECAYLINEAR, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Tunable Parameters ---
    # Weights for combining normalized factors. Tunable for optimal factor contribution.
    w_mom_resid = 1.05  # Tunable weight for residual momentum
    w_obv_slope = 0.95  # Tunable weight for OBV slope
    w_vol_ratio = 1.0   # Tunable weight for log volume ratio
    w_illiq_short = 0.6 # Tunable weight for the short-term illiquidity factor
    w_illiq_long = 0.4  # Tunable weight for the long-term illiquidity factor

    # DECAYLINEAR windows. Tunable for signal smoothing responsiveness.
    dl_win_mom_resid = 25 # Tunable DECAYLINEAR window for residual momentum
    dl_win_vol_ratio = 5
    dl_win_obv_slope = 10 # New DECAYLINEAR window for OBV slope
    dl_win_illiq_short = 5 # New DECAYLINEAR window for short-term illiquidity factor
    dl_win_illiq_long = 10 # New DECAYLINEAR window for long-term illiquidity factor

    # OBV normalization window. Tunable for OBV slope sensitivity.
    obv_norm_win = 42
    # Residual momentum window parameters
    mom_resid_long_window = 252 # Tunable long window for residual momentum
    mom_resid_short_window = 21 # Tunable short window for residual momentum

    # Minimum value for illiquidity factor calculation to prevent division by zero. Tunable for robustness.
    min_value_for_illiq = 1e-9

    # --- Residual Momentum Factor ---
    ret = panel["ret"].unstack("secid")  # daily total returns
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # daily IMOEX return
    # Calculate rolling beta of each stock to the market over 250 days
    beta = REGBETA(ret, mkt, 250)
    # Calculate residual returns: actual return minus market-driven return
    # Shift beta by 1 to avoid look-ahead bias, then multiply by market return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))
    # Calculate residual momentum using a ratio of mean residual returns over long and short windows
    # This provides a different perspective on momentum by comparing average performance.
    mom_resid = TS_MEAN(resid, mom_resid_long_window) / TS_MEAN(resid, mom_resid_short_window)

    # --- On-Balance-Volume (OBV) Slope Factor ---
    px = panel["adj_close"].unstack("secid")  # adjusted close prices
    vol = panel["volume"].unstack("secid")  # volume in shares
    # Calculate OBV: volume added on up-days, subtracted on down-days.
    # fillna(0.0) handles missing volume, assuming no trade for NaN.
    obv = (SIGN(DELTA(px, 1)) * vol.fillna(0.0)).cumsum()
    # Calculate OBV slope over 'obv_norm_win' days, normalized by a tunable window times the 126-day mean volume.
    # This aims to identify persistent volume accumulation/distribution and allows for tuning the normalization.
    obv_slope = DELTA(obv, obv_norm_win) / (obv_norm_win * TS_MEAN(vol, 126))

    # --- Log Volume Ratio Factor ---
    # This factor aims to capture changes in liquidity or investor interest by comparing
    # short-term cumulative volume to long-term cumulative volume, using logarithmic scaling
    # to handle potential skewness in volume data.
    log_vol_short = LOG(TS_SUM(vol, 20)) # Log of 20-day cumulative volume
    log_vol_long = LOG(TS_SUM(vol, 60))  # Log of 60-day cumulative volume
    vol_ratio_factor = log_vol_short / log_vol_long # Ratio of short-term to long-term log volume

    # --- New Factor: Residual Illiquidity (Amihud-like) ---
    # This factor aims to capture idiosyncratic illiquidity, leveraging residual returns
    # and normalizing by trading value. High values indicate higher illiquidity.
    value = panel["value"].unstack("secid") # daily turnover in rubles
    # Calculate absolute residual returns for illiquidity measure
    abs_resid_ret = resid.abs()

    # Amihud-like illiquidity: absolute residual return divided by value.
    # Replace zero values with a small number to avoid division by zero errors, using a tunable minimum.
    illiq_base = abs_resid_ret.div(value.where(value > 0).replace(0, min_value_for_illiq))

    # Short-term illiquidity component, smoothed over 21 days.
    illiq_factor_short = TS_MEAN(illiq_base, 21)
    # Long-term illiquidity component, smoothed over 63 days.
    illiq_factor_long = TS_MEAN(illiq_base, 63)

    # --- Factor Combination ---
    # Normalize all factors using ZSCORE to put them on a comparable scale
    # This ensures neither factor dominates the combined signal due to magnitude differences
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_vol_ratio = ZSCORE(vol_ratio_factor)
    normalized_illiq_short = ZSCORE(illiq_factor_short)
    normalized_illiq_long = ZSCORE(illiq_factor_long)

    # Combine the normalized factors with explicit weights and DECAYLINEAR smoothing.
    # Explicit weights allow for tuning the contribution of each factor, improving flexibility.
    combined_factor = (
        w_mom_resid * DECAYLINEAR(normalized_mom_resid, dl_win_mom_resid) +
        w_obv_slope * DECAYLINEAR(normalized_obv_slope, dl_win_obv_slope) + # OBV now decayed
        w_vol_ratio * DECAYLINEAR(normalized_vol_ratio, dl_win_vol_ratio) +
        w_illiq_short * DECAYLINEAR(normalized_illiq_short, dl_win_illiq_short) + # Short-term illiquidity factor added
        w_illiq_long * DECAYLINEAR(normalized_illiq_long, dl_win_illiq_long) # Long-term illiquidity factor added
    )

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)