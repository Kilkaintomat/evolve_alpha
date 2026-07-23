from __future__ import annotations

import pandas as pd

from helper import RANK, DELTA, TS_MEAN, TS_STD, ZSCORE, REGBETA, TS_SUM, SIGN, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Tunable Parameters for OBV Factor (retained from parent) ---
    obv_window = 21  # Window for OBV slope calculation. Tunable.
    vol_window = 63  # Window for mean volume normalization. Tunable.
    px_std_window = 5  # Window for standard deviation of price changes for smooth sign. Tunable.

    # --- Tunable Parameters for Residual Momentum Factor (new) ---
    beta_window = 126  # Tunable window for REGBETA, to improve beta responsiveness to market regimes
    long_mom_window = 252  # Tunable long window for residual momentum
    short_mom_window = 21  # Tunable short window for residual momentum, allowing optimization of short-term reversal capture

    # --- OBV Slope Factor (from Parent 2) ---
    px = panel["adj_close"].unstack("secid")  # Adjusted close prices
    vol = panel["volume"].unstack("secid")  # Volume in shares

    # Normalize daily price change by its standard deviation to create a smoother 'sign'
    # This replaces the hard `SIGN` function to capture more nuanced price movements.
    smooth_price_change = DELTA(px, 1) / TS_STD(px, px_std_window)

    # Calculate OBV: volume multiplied by the smooth price change, accumulated over time
    # Using fillna(0.0) for volume to handle missing data points gracefully
    obv = (smooth_price_change * vol.fillna(0.0)).cumsum()

    # Calculate the slope of OBV over a tunable window
    # Normalized by the mean volume over another tunable window to make it cross-sectionally comparable
    obv_slope = DELTA(obv, obv_window) / (obv_window * TS_MEAN(vol, vol_window))

    # --- Residual Momentum Factor (introduced from Parent 1's lineage) ---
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

    # --- Factor Combination ---
    # Normalize both factors using ZSCORE to put them on a comparable scale.
    # This ensures neither factor dominates the combined signal due to magnitude differences
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_mom_resid = ZSCORE(mom_resid)

    # Combine the normalized factors. Equal weighting is used initially, but can be made tunable.
    # The objective is to leverage both volume-based and momentum-based signals.
    combined_factor = normalized_obv_slope + normalized_mom_resid

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)