from __future__ import annotations

import pandas as pd
import numpy as np # Import numpy for correlation coefficient

from helper import RANK, REGBETA, TS_SUM, SIGN, DELTA, TS_MEAN, ZSCORE, LOG, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Define tunable window parameters for various factor components
    beta_window = 60  # Tunable window for rolling beta calculation (e.g., from 30 to 120)
    mom_resid_long_window = 180 # Tunable long window for residual momentum (e.g., from 120 to 300)
    mom_resid_short_window = 10 # Tunable short window for residual momentum (e.g., from 5 to 30)
    obv_slope_window = 42 # Window for OBV delta to calculate slope, made tunable
    obv_mean_vol_window = 126 # Window for mean volume normalization, made tunable
    price_path_r2_window = 63 # Window for price path R-squared calculation, made tunable
    corr_window = 21 # Window for price-volume correlation, made tunable
    vwap_pressure_window = 5 # Window for VWAP vs Close pressure (e.g., from 3 to 10)

    # --- Residual Momentum Factor ---
    ret = panel["ret"].unstack("secid")  # daily total returns
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # daily IMOEX return
    # Calculate rolling beta of each stock to the market
    # Using a tunable beta_window for adaptability.
    beta = REGBETA(ret, mkt, beta_window)
    # Calculate residual returns: actual return minus market-driven return
    # Shift beta by 1 to avoid look-ahead bias, then multiply by market return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))
    # Calculate residual momentum: sum of residual returns over tunable long window minus short window.
    # This captures the longer-term trend while avoiding short-term reversals.
    mom_resid = TS_SUM(resid, mom_resid_long_window) - TS_SUM(resid, mom_resid_short_window)

    # --- On-Balance-Volume (OBV) Slope Factor ---
    px = panel["adj_close"].unstack("secid")  # adjusted close prices
    vol = panel["volume"].unstack("secid")  # volume in shares
    # Calculate OBV: volume added on up-days, subtracted on down-days.
    # fillna(0.0) handles missing volume, assuming no trade for NaN.
    obv = (SIGN(DELTA(px, 1)) * vol.fillna(0.0)).cumsum()

    # Calculate OBV slope over obv_slope_window days, normalized by the obv_mean_vol_window-day mean volume.
    # This aims to identify persistent volume accumulation/distribution and is now more adaptable with tunable windows.
    obv_slope = DELTA(obv, obv_slope_window) / TS_MEAN(vol, obv_mean_vol_window)

    # --- Price Path Quality Factor ---
    # Calculate R-squared of the log-return path against time over price_path_r2_window days.
    # This measures the linearity and quality of the price trend using log-returns instead of log-prices.
    # The lambda function computes R-squared of a linear regression of log-returns against time.
    price_path_r2 = px.rolling(window=price_path_r2_window).apply(lambda x:
        np.corrcoef(LOG(x).diff(1).dropna(), np.arange(len(x)-1))[0, 1]**2 if len(x) > 1 else np.nan, raw=False)

    # --- Price-Volume Correlation Factor ---
    # Calculate the correlation between log-price changes and log-volume changes.
    # This factor captures the relationship between price movement and trading activity.
    price_volume_corr = CORR(LOG(px).diff(), LOG(vol.fillna(0.0)).diff(), corr_window)

    # --- VWAP Pressure Factor ---
    # Calculate the difference between closing price and VWAP, normalized by VWAP.
    # This factor measures if the closing price is stronger or weaker than the average traded price, indicating buying/selling pressure.
    vwap = panel["vwap"].unstack("secid")
    close = panel["close"].unstack("secid")
    vwap_pressure = (close - vwap) / vwap.rolling(window=vwap_pressure_window).mean()

    # --- Factor Combination ---
    # Normalize factors using ZSCORE to put them on a comparable scale.
    # This ensures neither factor dominates the combined signal due to magnitude differences.
    normalized_mom_resid = ZSCORE(mom_resid)
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_price_path_r2 = ZSCORE(price_path_r2)
    normalized_price_volume_corr = ZSCORE(price_volume_corr)
    normalized_vwap_pressure = ZSCORE(vwap_pressure)

    # Combine the normalized factors additively.
    # Combining distinct drivers of alpha (residual momentum, volume flow, trend quality, price-volume interaction, and VWAP pressure)
    # should lead to a more robust and higher-performing overall factor.
    combined_factor = normalized_mom_resid + normalized_obv_slope + normalized_price_path_r2 + normalized_price_volume_corr + normalized_vwap_pressure

    # Rank the combined factor cross-sectionally to get the final signal.
    # Removed SCALE as RANK inherently performs a similar normalization.
    return RANK(combined_factor)