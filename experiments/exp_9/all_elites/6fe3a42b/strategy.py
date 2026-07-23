from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, TS_SUM, SIGN, DELTA, TS_MEAN, ZSCORE, DECAYLINEAR, LOG


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Residual Momentum Factor (from Parent 1) ---
    ret = panel["ret"].unstack("secid")  # daily total returns
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # daily IMOEX return

    # Parameterized beta window for more adaptive beta calculation
    beta_window = 126  # Tunable window for REGBETA, changed from 250
    # Calculate rolling beta of each stock to the market over `beta_window` days
    beta = REGBETA(ret, mkt, beta_window)
    # Calculate residual returns: actual return minus market-driven return
    # Shift beta by 1 to avoid look-ahead bias, then multiply by market return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))

    # Parameterized momentum windows for more adaptive residual momentum
    long_mom_window = 126  # Tunable long window for residual momentum, changed from 252
    short_mom_window = 21  # Tunable short window for residual momentum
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
    vol_norm_window = 42  # Parameterized slope delta window, changed from 21
    mean_vol_window = 252 # Parameterized mean volume window, changed from 126
    # Calculate OBV slope over `vol_norm_window` days, normalized by a tunable window
    # times the `mean_vol_window`-day mean volume. This aims to identify persistent
    # volume accumulation/distribution and allows for tuning the normalization.
    obv_slope = DELTA(obv, vol_norm_window) / (vol_norm_window * TS_MEAN(vol, mean_vol_window))

    # --- New Factor: Log Volume Ratio ---
    # This factor aims to capture changes in liquidity or investor interest by comparing
    # short-term cumulative volume to long-term cumulative volume, using logarithmic scaling
    # to handle potential skewness in volume data.
    vol_ratio_short_window = 21  # Parameterized short window for future tuning
    vol_ratio_long_window = 63  # Parameterized long window for future tuning
    log_vol_short = LOG(TS_SUM(vol, vol_ratio_short_window))  # Log of short-term cumulative volume
    log_vol_long = LOG(TS_SUM(vol, vol_ratio_long_window))  # Log of long-term cumulative volume
    vol_ratio_factor = log_vol_short / log_vol_long  # Ratio of short-term to long-term log volume

    # --- Factor Combination ---
    # Normalize all factors using ZSCORE to put them on a comparable scale
    # This ensures neither factor dominates the combined signal due to magnitude differences
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_vol_ratio = ZSCORE(vol_ratio_factor)

    # Define tunable decay windows for DECAYLINEAR to allow for optimization of factor contributions
    mom_decay_window = 20 # Tunable decay window for residual momentum
    obv_decay_window = 10 # Tunable decay window for OBV slope
    vol_decay_window = 5  # Tunable decay window for log volume ratio

    # Combine the normalized factors with DECAYLINEAR applied to all, and add an interaction term.
    # This introduces dynamic weighting and accounts for potential non-linear relationships.
    combined_factor = (
        DECAYLINEAR(normalized_mom_resid, mom_decay_window) +
        DECAYLINEAR(normalized_obv_slope, obv_decay_window) +
        DECAYLINEAR(normalized_vol_ratio, vol_decay_window) +
        normalized_mom_resid * normalized_obv_slope # Interaction term to capture non-linear relationships
    )

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)