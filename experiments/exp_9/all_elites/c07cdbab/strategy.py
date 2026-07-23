from __future__ import annotations

import pandas as pd
import numpy as np # Import numpy for correlation coefficient

from helper import RANK, REGBETA, TS_SUM, SIGN, DELTA, TS_MEAN, ZSCORE, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Residual Momentum Factor ---
    ret = panel["ret"].unstack("secid")  # daily total returns
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # daily IMOEX return

    # Parameterized beta calculation window for adaptability
    beta_window = 90 # Window for REGBETA calculation, made tunable
    beta = REGBETA(ret, mkt, beta_window)

    # Calculate residual returns: actual return minus market-driven return
    # Shift beta by 1 to avoid look-ahead bias, then multiply by market return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))

    # Parameterized residual momentum windows for adaptability
    mom_resid_long_window = 252 # Long window for residual momentum, made tunable
    mom_resid_short_window = 21 # Short window for residual momentum, made tunable
    # Calculate residual momentum: sum of residual returns over a year minus last month (12-1)
    # This captures the longer-term trend while avoiding short-term reversals
    mom_resid = TS_SUM(resid, mom_resid_long_window) - TS_SUM(resid, mom_resid_short_window)

    # --- On-Balance-Volume (OBV) Slope Factor ---
    px = panel["adj_close"].unstack("secid")  # adjusted close prices
    vol = panel["volume"].unstack("secid")  # volume in shares
    # Calculate OBV: volume added on up-days, subtracted on down-days.
    # fillna(0.0) handles missing volume, assuming no trade for NaN.
    obv = (SIGN(DELTA(px, 1)) * vol.fillna(0.0)).cumsum()

    # Define OBV slope window and mean volume window for adaptability
    obv_slope_window = 42 # Window for OBV delta to calculate slope, made tunable
    obv_mean_vol_window = 126 # Window for mean volume normalization, made tunable

    # Calculate OBV slope over obv_slope_window days, normalized by the ZSCORE of the obv_mean_vol_window-day mean volume.
    # This aims to identify persistent volume accumulation/distribution and is now more adaptable and robust.
    # Added a small constant to the denominator to prevent division by zero.
    obv_slope = DELTA(obv, obv_slope_window) / (ZSCORE(TS_MEAN(vol, obv_mean_vol_window)) + 1e-6)

    # --- Price Path Quality Factor (New Mechanism) ---
    # Calculate R-squared of the log-price path against time over 63 days.
    # This measures the linearity and quality of the price trend.
    # np.corrcoef(x, np.arange(len(x)))[0, 1] gives the correlation coefficient,
    # squaring it gives R-squared.
    price_path_r2 = LOG(px).rolling(window=63).apply(lambda x: np.corrcoef(x, np.arange(len(x)))[0, 1]**2, raw=False)

    # --- Factor Combination ---
    # Normalize factors using ZSCORE to put them on a comparable scale.
    # This ensures neither factor dominates the combined signal due to magnitude differences.
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_price_path_r2 = ZSCORE(price_path_r2)

    # Combine the three normalized factors additively.
    # Introducing a new factor and combining them additively creates a diversified signal.
    # The idea is that combining distinct drivers of alpha (residual momentum, volume flow, and trend quality)
    # could lead to a more robust and higher-performing overall factor.
    combined_factor = normalized_mom_resid + normalized_obv_slope + normalized_price_path_r2

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)